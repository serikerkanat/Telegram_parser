const path = require('path');
const { spawn } = require('child_process');

const ROOT_DIR = path.resolve(__dirname, '..', '..', '..');
const DEFAULT_PYTHON_EXECUTABLE = path.join(ROOT_DIR, '.python', 'python.exe');
const DEFAULT_REALTIME_PARSER = path.join(ROOT_DIR, 'python_version', 'realtime_parser.py');
const MAX_RECENT_MESSAGES = 30;
const MAX_RECENT_OFFERS = 80;

const safeNumber = (value) => {
  if (value === null || value === undefined || value === '') {
    return null;
  }
  const normalized = String(value).replace(/\s+/g, '').replace(/(\d),(\d{3}\b)/g, '$1$2').replace(',', '.');
  const parsed = Number(normalized);
  return Number.isFinite(parsed) ? parsed : null;
};

const toFeedOffer = (offer) => ({
  id: `${offer.source_message_id || 'msg'}:${offer.raw_text || ''}:${offer.route_from || ''}:${offer.route_to || ''}`.slice(0, 180),
  sourceMessageId: offer.source_message_id,
  date: offer.source_message_date,
  sender: offer.source_sender || '',
  rawText: offer.raw_text || '',
  cleanedText: offer.cleaned_text || '',
  from: offer.route_from || '',
  to: offer.route_to || '',
  normalizedRoute: offer.route_from && offer.route_to ? `${offer.route_from} - ${offer.route_to}` : '',
  phone: offer.phone || '',
  price: offer.price || '',
  currency: offer.currency || '',
  vehicleType: offer.vehicle_type || '',
  loadingType: offer.loading_type || '',
  loadingDate: offer.loading_date || '',
  volume: offer.volume_m3 || '',
  weight: offer.weight_tons || '',
  contact: offer.contact_name || '',
  telegram: offer.telegram_username || '',
  company: offer.company_name || '',
  comment: offer.comment || '',
  status: offer.status || 'needs_review',
  reviewReasons: Array.isArray(offer.review_reasons) ? offer.review_reasons : [],
  fieldConfidence: offer.field_confidence || {},
});

class RealtimeShowcaseService {
  constructor() {
    this.pythonExecutable = process.env.PYTHON_EXECUTABLE || DEFAULT_PYTHON_EXECUTABLE;
    this.realtimeParserScript = process.env.REALTIME_PARSER_SCRIPT || DEFAULT_REALTIME_PARSER;
    this.clients = new Set();
    this.reset();
  }

  reset() {
    this.sessionStartedAt = new Date().toISOString();
    this.lastUpdatedAt = null;
    this.sessionTotals = {
      messages: 0,
      offers: 0,
      clean: 0,
      needs_review: 0,
      rejected: 0,
      llm_attempted: 0,
      llm_applied: 0,
      llm_failed: 0,
    };
    this.recentMessages = [];
    this.recentOffers = [];
    this.contactKeys = new Set();
    this.routeStats = new Map();
    this.vehicleTypeCounts = new Map();
    this.priceSum = 0;
    this.priceCount = 0;
  }

  async ingestMessage(payload, options = {}) {
    const parserResult = await this.parseMessage(payload, options);
    const event = this.buildMessageEvent(parserResult);

    this.sessionTotals.messages += 1;
    this.sessionTotals.offers += parserResult.totals?.offers || 0;
    this.sessionTotals.clean += parserResult.totals?.clean || 0;
    this.sessionTotals.needs_review += parserResult.totals?.needs_review || 0;
    this.sessionTotals.rejected += parserResult.totals?.rejected || 0;
    this.sessionTotals.llm_attempted += parserResult.totals?.llm_attempted || 0;
    this.sessionTotals.llm_applied += parserResult.totals?.llm_applied || 0;
    this.sessionTotals.llm_failed += parserResult.totals?.llm_failed || 0;

    this.lastUpdatedAt = event.message.receivedAt || new Date().toISOString();
    this.recentMessages.unshift(event.message);
    this.recentMessages = this.recentMessages.slice(0, MAX_RECENT_MESSAGES);

    for (const offer of event.offers) {
      this.recentOffers.unshift(offer);
      const priceValue = safeNumber(offer.price);
      if (priceValue !== null) {
        this.priceSum += priceValue;
        this.priceCount += 1;
      }

      if (offer.contact || offer.phone || offer.telegram) {
        this.contactKeys.add(`${offer.contact}|${offer.phone}|${offer.telegram}`);
      }

      if (offer.normalizedRoute) {
        const routeStats = this.routeStats.get(offer.normalizedRoute) || {
          route: offer.normalizedRoute,
          count: 0,
          rateSum: 0,
          rateCount: 0,
        };
        routeStats.count += 1;
        if (priceValue !== null) {
          routeStats.rateSum += priceValue;
          routeStats.rateCount += 1;
        }
        this.routeStats.set(offer.normalizedRoute, routeStats);
      }

      if (offer.vehicleType) {
        this.vehicleTypeCounts.set(offer.vehicleType, (this.vehicleTypeCounts.get(offer.vehicleType) || 0) + 1);
      }
    }

    this.recentOffers = this.recentOffers.slice(0, MAX_RECENT_OFFERS);
    const snapshot = this.getSnapshot();
    this.broadcast('snapshot', snapshot);
    return snapshot;
  }

  parseMessage(payload, { useLlm = false, llmModel } = {}) {
    const args = [this.realtimeParserScript];
    if (useLlm) {
      args.push('--use-llm');
      if (llmModel) {
        args.push('--llm-model', llmModel);
      }
    }

    return new Promise((resolve, reject) => {
      const child = spawn(this.pythonExecutable, args, {
        cwd: ROOT_DIR,
        env: {
          ...process.env,
          PYTHONIOENCODING: 'utf-8',
        },
        stdio: ['pipe', 'pipe', 'pipe'],
      });

      let stdout = '';
      let stderr = '';

      child.stdout.on('data', (chunk) => {
        stdout += chunk.toString('utf8');
      });

      child.stderr.on('data', (chunk) => {
        stderr += chunk.toString('utf8');
      });

      child.on('error', (error) => {
        reject(new Error(`Unable to start realtime parser: ${error.message}`));
      });

      child.on('close', (code) => {
        if (code !== 0) {
          reject(new Error(stderr.trim() || `Realtime parser exited with code ${code}`));
          return;
        }

        try {
          resolve(JSON.parse(stdout));
        } catch (error) {
          reject(new Error(`Invalid parser JSON response: ${error.message}`));
        }
      });

      child.stdin.write(JSON.stringify(payload));
      child.stdin.end();
    });
  }

  buildMessageEvent(parserResult) {
    const statusCounts = {
      clean: parserResult.totals?.clean || 0,
      needsReview: parserResult.totals?.needs_review || 0,
      rejected: parserResult.totals?.rejected || 0,
    };

    return {
      message: {
        id: parserResult.message?.id,
        date: parserResult.message?.date,
        sender: parserResult.message?.sender || 'Unknown sender',
        chatId: parserResult.message?.chatId ?? null,
        chatTitle: parserResult.message?.chatTitle || '',
        chatUsername: parserResult.message?.chatUsername || '',
        rawText: parserResult.message?.rawText || '',
        cleanedText: parserResult.message?.cleanedText || '',
        receivedAt: parserResult.message?.receivedAt || new Date().toISOString(),
        offerCount: parserResult.totals?.offers || 0,
        statusCounts,
      },
      offers: Array.isArray(parserResult.offers) ? parserResult.offers.map(toFeedOffer) : [],
    };
  }

  getSnapshot() {
    const vehicleTotal = Array.from(this.vehicleTypeCounts.values()).reduce((sum, count) => sum + count, 0);
    const topRoutes = Array.from(this.routeStats.values())
      .sort((left, right) => right.count - left.count)
      .slice(0, 5)
      .map((route) => ({
        route: route.route,
        count: route.count,
        avgRate: route.rateCount > 0 ? Math.round(route.rateSum / route.rateCount) : 0,
      }));

    const truckTypeStats = Array.from(this.vehicleTypeCounts.entries())
      .sort((left, right) => right[1] - left[1])
      .slice(0, 5)
      .map(([type, count]) => ({
        type,
        count,
        percentage: vehicleTotal > 0 ? Math.round((count / vehicleTotal) * 100) : 0,
      }));

    return {
      sessionStartedAt: this.sessionStartedAt,
      lastUpdatedAt: this.lastUpdatedAt,
      totals: { ...this.sessionTotals },
      stats: {
        totalMessages: this.sessionTotals.messages,
        totalOffers: this.sessionTotals.offers,
        cleanOffers: this.sessionTotals.clean,
        needsReviewOffers: this.sessionTotals.needs_review,
        rejectedOffers: this.sessionTotals.rejected,
        averageRate: this.priceCount > 0 ? Math.round(this.priceSum / this.priceCount) : 0,
        uniqueContacts: this.contactKeys.size,
        topRoutes,
        truckTypeStats,
      },
      recentMessages: this.recentMessages,
      recentOffers: this.recentOffers,
      connection: {
        liveClients: this.clients.size,
      },
    };
  }

  addClient(res) {
    this.clients.add(res);
    return () => {
      this.clients.delete(res);
    };
  }

  broadcast(eventName, data) {
    const payload = `event: ${eventName}\ndata: ${JSON.stringify(data)}\n\n`;
    for (const client of this.clients) {
      client.write(payload);
    }
  }
}

module.exports = new RealtimeShowcaseService();
