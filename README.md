# InnovationRadar AI — Discover. Analyze. Innovate.

An automated, zero-database Python & Streamlit application that discovers trending innovations across 14 engineering and science industries, analyzes them (rule-based zero-API mode or optional Gemini API), generates a responsive HTML newsletter, and emails every subscriber individually via Gmail SMTP.

## Project Structure

```
InnovationRadar-AI/
├── app.py
├── innovation_fetcher.py
├── innovation_analyzer.py
├── email_sender.py
├── subscriber_manager.py
├── newsletter_template.html
├── subscribers.json
├── requirements.txt
├── .env.example
└── README.md
```

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 1. Create a Gmail App Password

1. Sign in to your Google Account at [myaccount.google.com](https://myaccount.google.com).
2. Open **Security** and turn on **2-Step Verification**.
3. Search for **App passwords** and create a new password named `InnovationRadar AI`.
4. Copy the generated 16-character password (no spaces needed).

## 2. Configure Credentials

Copy `.env.example` to `.env` and fill in your credentials:

```env
GMAIL_ADDRESS=your_email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
GEMINI_API_KEY=  # Optional; leave blank for rule-based analysis
```

Never hardcode your Gmail password or commit `.env` to version control.

## 3. Manage Subscribers (JSON Only — No Database)

Open the **Subscriber Management** tab inside Streamlit to:
- Add or remove subscribers
- Validate emails and prevent duplicates automatically
- Import subscribers from a CSV file (`name,email`)
- Export the subscriber list as CSV

All changes persist in `subscribers.json`.

## 4. Fetch Innovations & Automate Newsletter Delivery

- Use **Fetch Only** to test RSS discovery and preview the generated HTML newsletter without sending email.
- Click **Fetch Innovations & Send Newsletter** and confirm inside the dialog to automatically run all 9 steps: fetch feeds, extract articles, deduplicate, classify across 14 industries, analyze, render the HTML newsletter, send individually to all valid subscribers, and show the delivery report.
