# 🌱 MK Agro — Customer & Payment Management System

A business management application built with **Python and Streamlit** to help manage fertilizer sales, customer records, invoices, payments, and outstanding balances through a simple, user-friendly interface.

## 📌 Overview

MK Agro helps simplify daily business operations by bringing customer and financial records into one application. It provides an organized way to track sales, record payments, monitor outstanding balances, and review business activity.

The application is designed to work on desktop and mobile screens.

## ✨ Features

- 🔐 **User Authentication** — Login and account management.
- 📊 **Business Dashboard** — View key business metrics and sales activity.
- 👥 **Customer Management** — Add, search, update, and manage customer records.
- 🧾 **Sales & Invoices** — Record sales, generate invoices, and review transaction history.
- 💰 **Payment Tracking** — Record customer payments and monitor outstanding balances.
- 📈 **Financial Overview** — Track sales, payments, and customer balances.
- 💾 **Database Backup & Restore** — Download database backups and restore records from a valid backup file.
- 📱 **Responsive Interface** — Designed for convenient use on computers and mobile devices.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | Web interface |
| SQLite | Database management |
| Pandas | Data processing |
| Plotly | Interactive charts and visualizations |
| ReportLab | PDF generation |
| Git & GitHub | Version control and source code hosting |

## 📁 Project Structure

```text
mk_agro/
├── main.py
├── db_functions.py
├── ui_functions.py
├── requirements.txt
├── README.md
└── pages/
    ├── account.py
    ├── add_record.py
    ├── backup_restore.py
    ├── customer.py
    ├── dashboard.py
    ├── invoices.py
    └── payments.py
```

The SQLite database is created and managed by the application's database module. Database files and private backups should not be committed to GitHub.

## ⚙️ Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/arjumand547/MK-Agro.git
cd MK-Agro
```


### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python -m streamlit run main.py
```

Open the local URL displayed in your terminal to use the application.

## 💾 Database & Backups

MK Agro uses SQLite to store application records, including customers, invoices, payments, and user accounts.

- Create and retain regular database backups.
- Store backups in a secure location outside the application.
- Verify backup files and test restoration before relying on them.
- Never commit business databases, customer information, passwords, or backup files to a public repository.

**Deployment note:** A local SQLite database does not automatically synchronize with a deployed application. Streamlit Community Cloud's local filesystem should not be treated as permanent business storage. A reliable persistent database solution is recommended before using the deployed application for important business transactions.

## 🔒 Security

- Keep business data and database backups private.
- Use strong account credentials.
- Restrict access to backup and restoration functionality.
- Never publish passwords, API keys, or other secrets in source code.

## 🚀 Deployment

The application can be deployed using Streamlit Community Cloud by connecting the GitHub repository and setting the main application file to `main.py`.

Ensure dependencies are listed in `requirements.txt` and verify database persistence, authentication, and backup restoration before production use.

## 👨‍💻 Development

This project was developed to simplify customer, sales, invoice, and payment management for an agricultural business.

## 📄 License

No license has been specified yet. All rights are reserved by the project owner unless a license is added.
