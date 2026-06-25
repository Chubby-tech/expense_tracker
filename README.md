# Expense Tracker API

A secure, user-scoped personal expense tracking REST API built with Python, Django, and Django REST Framework (DRF). 

This project isolates data by user, ensuring users can only view, edit, or summarize their own categories and expenses. It also enforces category ownership (you cannot associate an expense with a category you don't own) and strictly validates the format of monthly filter requests.

---

## Features
* **User Isolation**: All operations are restricted to the authenticated user's records.
* **Category CRUD**: Users can create labels (e.g., Food, Rent) for grouping expenses.
* **Expense CRUD**: Standard endpoints to manage expenses.
* **Category Ownership Validation**: Rejects any request attempting to link an expense to a category belonging to another user.
* **Monthly Summary**: Returns total spend and category-wise breakdown for a specific month.
* **Strict Validation**: Validates the month query parameter against the `YYYY-MM` format.

---

## 1. Prerequisites & Setup

Make sure you have Python 3 installed.

### Step 1: Clone or Navigate to the Directory
Ensure you are in the root directory:
```bash
cd /home/chubby/Expense_Tracker
```

### Step 2: Set up Virtual Environment & Install Dependencies
1. Create a Python virtual environment:
   ```bash
   python3 -m venv .venv
   ```
2. Activate it:
   * **Linux/macOS**:
     ```bash
     source .venv/bin/activate
     ```
   * **Windows** (Command Prompt):
     ```cmd
     .venv\Scripts\activate
     ```
3. Upgrade pip and install the requirements:
   ```bash
   pip install --upgrade pip
   ```
   ```bash
   pip install -r requirements.txt
   ```

### Step 3: Run Database Migrations
Create and set up the SQLite database:
```bash
python manage.py makemigrations
python manage.py migrate
```

---

## 2. Automated Testing

To run the automated suite of 9 integration tests verifying access control, category validations, and monthly aggregations:

```bash
python manage.py test
```

If everything is set up correctly, you will see an output ending with:
```text
Ran 9 tests in ...s

OK
```

---

## 3. Manual Testing

To test the endpoints manually, run the local development server and authenticate requests.

### Step 1: Start the Development Server
```bash
python manage.py runserver
```
The server will start at `http://127.0.0.1:8000/`.

### Step 2: Create a Superuser
Open a new terminal window, navigate to the project directory, activate the `.venv`, and create an administrative user:
```bash
python manage.py createsuperuser
```
Follow the prompts to enter a **username**, **email**, and **password**.

### Step 3: Generate an Auth Token
The API uses Token Authentication. You can generate a token for your user via the Django python shell:
```bash
python manage.py shell
```
Inside the interactive shell, run:
```python
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token

User = get_user_model()
user = User.objects.get(username="YOUR_USERNAME")
token, created = Token.objects.get_or_create(user=user)
print(token.key)
```
Copy the printed token key (e.g. `9f8e7d...`). You will use it in all API requests.

---

## 4. REST API Endpoint Guide & cURL Examples

In the examples below, replace `<TOKEN>` with the token key generated in Step 3.

### A. Categories Management
#### 1. Create a Category
```bash
curl -X POST http://127.0.0.1:8000/api/categories/ \
  -H "Authorization: Token <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name": "Groceries"}'
```
*Expected Response (`201 Created`):*
```json
{"id": 1, "name": "Groceries"}
```

#### 2. List Your Categories
```bash
curl -X GET http://127.0.0.1:8000/api/categories/ \
  -H "Authorization: Token <TOKEN>"
```

---

### B. Expense Management
#### 1. Create an Expense
Replace `"category": 1` with your category's ID:
```bash
curl -X POST http://127.0.0.1:8000/api/expenses/ \
  -H "Authorization: Token <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "category": 1,
    "title": "Supermarket checkout",
    "amount": "67.40",
    "date": "2026-06-25",
    "description": "Weekly grocery shopping"
  }'
```

#### 2. List Your Expenses
```bash
curl -X GET http://127.0.0.1:8000/api/expenses/ \
  -H "Authorization: Token <TOKEN>"
```

#### 3. Update an Expense
```bash
curl -X PUT http://127.0.0.1:8000/api/expenses/1/ \
  -H "Authorization: Token <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "category": 1,
    "title": "Supermarket checkout (Updated)",
    "amount": "70.00",
    "date": "2026-06-25",
    "description": "Adjusted receipt amount"
  }'
```

#### 4. Delete an Expense
```bash
curl -X DELETE http://127.0.0.1:8000/api/expenses/1/ \
  -H "Authorization: Token <TOKEN>"
```

---

### C. Validation & Summary Endpoints
#### 1. Test Category Ownership Validation (Boundary Test)
If you try to create an expense using a category ID that belongs to another user (or doesn't exist), it will reject the request:
```bash
curl -X POST http://127.0.0.1:8000/api/expenses/ \
  -H "Authorization: Token <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "category": 999,
    "title": "Hack attempt",
    "amount": "10.00",
    "date": "2026-06-25"
  }'
```
*Expected Response (`400 Bad Request`):*
```json
{"category": ["This category does not belong to you."]}
```

#### 2. Get Monthly Summary
Retrieve your calculated spending summary for `June 2026`:
```bash
curl -X GET "http://127.0.0.1:8000/api/expenses/monthly-summary/?month=2026-06" \
  -H "Authorization: Token <TOKEN>"
```
*Expected Response (`200 OK`):*
```json
{
  "month": "2026-06",
  "total_spending": 67.40,
  "by_category": {
    "Groceries": 67.40
  }
}
```

#### 3. Test Monthly Summary Validation (Boundary Test)
Send a request with an invalid month format (e.g. `2026-13` or `2026/06`):
```bash
curl -X GET "http://127.0.0.1:8000/api/expenses/monthly-summary/?month=2026-13" \
  -H "Authorization: Token <TOKEN>"
```
*Expected Response (`400 Bad Request`):*
```json
{"month": ["The 'month' query parameter must be in YYYY-MM format."]}
```
