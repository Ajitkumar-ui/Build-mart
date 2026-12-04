CONSTRUCTION MATERIALS COMPARISON, BOOKING AND DELIVERY APP

REQUIREMENTS
- Windows 10/11
- Python 3.10 or newer
- VS Code (recommended)

RUN ON WINDOWS
1. Extract this ZIP.
2. Open the extracted construction_materials_app folder in VS Code.
3. Open Terminal > New Terminal.
4. Run: py -m venv venv
5. Run: venv\Scripts\activate
6. Run: py -m pip install -r requirements.txt
7. Run: py app.py
8. Open http://127.0.0.1:5000 in your browser.

ADMIN LOGIN
Email: admin@example.com
Password: admin123

CUSTOMER
Register a new account from the website.

FEATURES
- Customer registration and login
- Construction material catalogue
- Search and compare supplier prices
- Book materials with quantity and delivery address
- Customer order history and delivery status
- Admin adds/deletes materials and updates order status

NOTES
- Sample supplier names and prices are demonstration data. Replace them with verified local supplier information for your project presentation.
- Delivery tracking is a status-based academic demonstration; it does not connect to a real courier or GPS.
- Change app.secret_key before any real deployment.
