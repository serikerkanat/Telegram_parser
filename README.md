# Telegram Logistics Parser

A powerful system for parsing logistics and cargo transportation offers from Telegram messages. The project includes both Python rule-based parsing and real-time processing capabilities.

##  Features

- **Rule-based parsing**: Extract structured data from unstructured Telegram messages
- **Real-time processing**: Live message parsing with instant frontend updates
- **Multiple output formats**: JSON, CSV with UTF-8 BOM for Excel compatibility
- **LLM fallback**: Gemini AI integration for complex cases
- **Confidence scoring**: Automated validation and quality assessment
- **React frontend**: Modern web interface for viewing parsed offers

##  Project Structure

```
Telegram_parser/
├── python_version/          # Python parsing engine
│   ├── main.py             # Main entry point
│   ├── telegram_listener.py # Real-time Telegram listener
│   ├── telegram_logistics_parser/ # Core parsing logic
│   ├── output/             # Generated results (gitignored)
│   └── sessions/           # Telegram session files
├── new/cargo/              # React frontend
│   ├── src/                # Frontend source code
│   └── server/             # Node.js backend
├── result.json             # Input data for parsing
└── .python/               # Portable Python distribution
```

##  Installation & Setup

### Prerequisites

- Windows OS (project configured for Windows)
- Telegram account with API access
- Node.js 18+ (for frontend)
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/serikerkanat/Telegram_parser.git
cd Telegram_parser
```

### 2. Telegram API Setup

1. Create a Telegram application at https://my.telegram.org/apps
2. Get `API ID` and `API Hash`
3. Configure environment variables in `python_version/.env`:

```env
# Telegram API Credentials
TG_API_ID=your_api_id
TG_API_HASH=your_api_hash
TG_PHONE=+7XXXXXXXXXX

# Optional: Source chat filters
TG_SOURCE_CHATS=@logistics_group,@cargo_channel,-1001234567890
TG_USE_LLM=false
TG_INCLUDE_OUTGOING=false

# Optional: Gemini API for LLM fallback
GOOGLE_API_KEY=your_gemini_api_key
```

### 3. Frontend Setup

```powershell
# Install backend dependencies
cd new\cargo\server
npm install

# Install frontend dependencies
cd ..\cargo
npm install
```

##  Usage

### Basic Parsing

Parse existing Telegram export data:

```powershell
# Basic parsing
& '.\.python\python.exe' '.\python_version\main.py' --input result.json --out-dir python_version\output

# Limited run for testing
& '.\.python\python.exe' '.\python_version\main.py' --input result.json --out-dir python_version\output --limit 200
```

### LLM-Enhanced Parsing

Use Gemini AI for complex cases:

```powershell
& '.\.python\python.exe' '.\python_version\main.py' --input result.json --out-dir python_version\output_gemini --use-llm --llm-model gemini-2.5-flash --llm-max-items 200
```

### Real-time Processing

Start the complete real-time pipeline:

```powershell
# 1. Start backend server
cd new\cargo\server
npm run dev

# 2. Start frontend (in separate terminal)
cd new\cargo
npm run dev

# 3. Start Telegram listener (in separate terminal)
cd ..
& '.\.python\python.exe' '.\python_version\telegram_listener.py'
```

### Telegram Listener Commands

```powershell
# List available Telegram chats
& '.\.python\python.exe' '.\python_version\telegram_listener.py' --list-dialogs

# Validate configuration without starting listener
& '.\.python\python.exe' '.\python_version\telegram_listener.py' --validate-only

# Start listener with custom chat filters
& '.\.python\python.exe' '.\python_version\telegram_listener.py' --source-chats "@logistics_group,@cargo_channel"
```

##  Output Files

The parser generates several output files in the specified directory:

### JSON Files

- `result.json` - Complete parsing results with metadata
- `clean.json` - Successfully parsed offers (status: "clean")
- `needs_review.json` - Offers requiring manual review
- `rejected.json` - Invalid or spam messages
- `review_cases.json` - Sample of review cases for analysis

### CSV File

- `offers.csv` - All offers in CSV format (UTF-8 BOM for Excel)

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `TG_API_ID` | Telegram API ID | Required |
| `TG_API_HASH` | Telegram API Hash | Required |
| `TG_PHONE` | Your phone number with country code | Required |
| `TG_SOURCE_CHATS` | Comma-separated chat usernames/IDs | All chats |
| `TG_USE_LLM` | Enable LLM fallback in real-time | `false` |
| `TG_INCLUDE_OUTGOING` | Include your own messages | `false` |
| `GOOGLE_API_KEY` | Gemini API key for LLM fallback | Optional |

### Command Line Options

#### main.py

```bash
--input FILE          Input JSON file (default: result.json)
--out-dir DIR         Output directory (default: python_version/output)
--limit NUMBER        Process only first N messages
--use-llm            Enable LLM fallback processing
--llm-model MODEL    LLM model to use (default: gemini-2.5-flash)
--llm-max-items N    Maximum items to process with LLM (default: 200)
```

#### telegram_listener.py

```bash
--showcase-url URL   Backend endpoint URL
--source-chats LIST  Comma-separated chat filters
--phone NUMBER      Telegram phone number
--include-outgoing  Include outgoing messages
--use-llm          Enable LLM processing
--list-dialogs     Show available chats
--validate-only    Test configuration only
```

##  Testing

Run the test suite:

```powershell
& '.\.python\python.exe' '.\python_version\tests\pipeline_test.py'
```

##  Frontend Features

The React frontend provides:

- **Real-time updates**: Live offer display via Server-Sent Events
- **Filtering and search**: Find offers by route, price, date
- **Export functionality**: Download filtered results
- **Responsive design**: Works on desktop and mobile
- **Analytics dashboard**: Statistics and insights

### Access Points

- Frontend: http://localhost:5173
- Backend API: http://localhost:3001
- Real-time stream: http://localhost:3001/api/realtime-showcase/stream

##  Parsing Logic

The parser extracts the following information from messages:

### Core Fields

- **Route**: From and to locations
- **Price**: Rate and currency
- **Vehicle**: Truck type and specifications
- **Dates**: Loading date
- **Contact**: Phone numbers, names, usernames
- **Company**: Company names
- **Cargo**: Weight, volume, loading type
- **Comments**: Additional information

### Processing Pipeline

1. **Preprocessing**: Clean and normalize message text
2. **Extraction**: Identify potential values for each field
3. **Disambiguation**: Resolve conflicts and select best candidates
4. **Validation**: Apply business rules and quality checks
5. **Classification**: Assign status (clean/needs_review/rejected)

### Confidence Scoring

Each extracted field receives a confidence score:

- **High (0.8-1.0)**: Reliable extraction
- **Medium (0.5-0.8)**: Reasonable but uncertain
- **Low (0.0-0.5)**: May need manual review

##  Troubleshooting

### Common Issues

**Telegram authentication fails**
- Check `TG_API_ID` and `TG_API_HASH` in `.env`
- Verify phone number format: `+7XXXXXXXXXX`
- Ensure 2FA password if enabled

**Large file push errors**
- Output directories are in `.gitignore`
- Use `git filter-branch` to remove large files from history

**Frontend not updating**
- Ensure backend is running on port 3001
- Check browser console for SSE connection errors
- Verify Telegram listener is forwarding messages

**Parsing quality issues**
- Increase `--limit` for testing with more data
- Enable `--use-llm` for complex cases
- Review `needs_review.json` for problematic patterns

### Debug Commands

```powershell
# Test Telegram connection
& '.\.python\python.exe' '.\python_version\telegram_listener.py' --validate-only

# Check available chats
& '.\.python\python.exe' '.\python_version\telegram_listener.py' --list-dialogs

# Run with debug output
& '.\.python\python.exe' '.\python_version\main.py' --input result.json --out-dir debug_output --limit 10
```

##  Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

### Development Guidelines

- Follow existing code style
- Add comments for complex logic
- Update documentation for new features
- Test with real Telegram data

##  License

This project is licensed under the MIT License - see the LICENSE file for details.

##  Support

For issues and questions:

1. Check the troubleshooting section
2. Review existing GitHub issues
3. Create a new issue with detailed information
4. Include error logs and configuration details

##  Changelog

### v1.0.0
- Initial release
- Rule-based parsing engine
- Real-time processing
- React frontend
- LLM fallback support

---

**Note**: This project is designed for logistics and transportation professionals who need to extract structured data from Telegram cargo groups. Always comply with Telegram's terms of service and applicable privacy laws.
