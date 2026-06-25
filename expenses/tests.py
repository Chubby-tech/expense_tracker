from django.contrib.auth import get_user_model
from django.urls import reverse
# pyrefly: ignore [missing-import]
from rest_framework import status
# pyrefly: ignore [missing-import]
from rest_framework.test import APITestCase
from .models import Category, Expense

User = get_user_model()

class ExpenseTrackerAPITests(APITestCase):

    def setUp(self):
        # Create test users
        self.user1 = User.objects.create_user(
            username="user1",
            email="user1@example.com",
            password="testpassword123"
        )
        self.user2 = User.objects.create_user(
            username="user2",
            email="user2@example.com",
            password="testpassword123"
        )

        # Create categories for user1
        self.u1_food = Category.objects.create(user=self.user1, name="Food")
        self.u1_rent = Category.objects.create(user=self.user1, name="Rent")

        # Create categories for user2
        self.u2_food = Category.objects.create(user=self.user2, name="Food")
        self.u2_utilities = Category.objects.create(user=self.user2, name="Utilities")

        # URLs
        self.expense_list_url = reverse("expense-list")
        self.category_list_url = reverse("category-list")
        self.summary_url = reverse("expense-monthly-summary")

    def test_unauthenticated_access_denied(self):
        """Ensure unauthenticated users cannot access the endpoints."""
        response = self.client.get(self.expense_list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.client.post(self.expense_list_url, {})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.client.get(self.category_list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.client.get(self.summary_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_category_list_restricted_to_owner(self):
        """Ensure users can only see their own categories."""
        self.client.force_authenticate(user=self.user1)
        response = self.client.get(self.category_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # user1 has 2 categories
        self.assertEqual(len(response.data), 2)
        category_names = [cat["name"] for cat in response.data]
        self.assertIn("Food", category_names)
        self.assertIn("Rent", category_names)
        self.assertNotIn("Utilities", category_names)

    def test_category_creation_autobinds_user(self):
        """Ensure category is created and automatically owned by the authenticated user."""
        self.client.force_authenticate(user=self.user1)
        payload = {"name": "Entertainment"}
        response = self.client.post(self.category_list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Entertainment")
        
        # Verify database
        category = Category.objects.get(id=response.data["id"])
        self.assertEqual(category.user, self.user1)

    def test_expense_crud(self):
        """Ensure basic CRUD operations on expenses function correctly and are user-scoped."""
        self.client.force_authenticate(user=self.user1)
        
        # 1. Create Expense
        payload = {
            "category": self.u1_food.id,
            "title": "Lunch at restaurant",
            "amount": "25.50",
            "date": "2026-06-25",
            "description": "Lunch meeting with colleagues"
        }
        response = self.client.post(self.expense_list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        expense_id = response.data["id"]
        
        # 2. Retrieve Expense
        detail_url = reverse("expense-detail", args=[expense_id])
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Lunch at restaurant")
        self.assertEqual(response.data["category"], self.u1_food.id)
        self.assertEqual(response.data["category_name"], "Food")

        # 3. Update Expense
        payload["title"] = "Fancy Dinner"
        payload["amount"] = "150.00"
        response = self.client.put(detail_url, payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Fancy Dinner")
        self.assertEqual(response.data["amount"], "150.00")

        # 4. List Expenses (ensure user2's are not shown)
        # Create an expense for user2
        Expense.objects.create(
            user=self.user2,
            category=self.u2_food,
            title="User2 meal",
            amount=15.00,
            date="2026-06-25"
        )
        response = self.client.get(self.expense_list_url)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], expense_id)

        # 5. Delete Expense
        response = self.client.delete(detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Expense.objects.filter(id=expense_id).exists())

    def test_cannot_access_other_users_expense(self):
        """Ensure a user cannot retrieve, update, or delete another user's expense."""
        u2_expense = Expense.objects.create(
            user=self.user2,
            category=self.u2_food,
            title="User2 meal",
            amount=15.00,
            date="2026-06-25"
        )
        detail_url = reverse("expense-detail", args=[u2_expense.id])

        # Attempt to access using user1
        self.client.force_authenticate(user=self.user1)
        
        # GET -> 404
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        # PUT -> 404
        response = self.client.put(detail_url, {
            "category": self.u1_food.id,
            "title": "Hack",
            "amount": "1.00",
            "date": "2026-06-25"
        })
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        # DELETE -> 404
        response = self.client.delete(detail_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_category_ownership_validation_on_create(self):
        """Ensure user cannot assign a category owned by another user when creating an expense."""
        self.client.force_authenticate(user=self.user1)
        
        # Attempt to use user2's category (self.u2_food)
        payload = {
            "category": self.u2_food.id,
            "title": "Unauthorized category expense",
            "amount": "99.99",
            "date": "2026-06-25"
        }
        response = self.client.post(self.expense_list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("category", response.data)
        # Should raise validation error on category

    def test_category_ownership_validation_on_update(self):
        """Ensure user cannot update an expense with a category owned by another user."""
        self.client.force_authenticate(user=self.user1)
        
        expense = Expense.objects.create(
            user=self.user1,
            category=self.u1_food,
            title="Lunch",
            amount=10.00,
            date="2026-06-25"
        )
        detail_url = reverse("expense-detail", args=[expense.id])

        # Attempt to update the expense category to user2's category
        payload = {
            "category": self.u2_food.id,
            "title": "Updated title",
            "amount": "10.00",
            "date": "2026-06-25"
        }
        response = self.client.put(detail_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("category", response.data)

    def test_monthly_summary_validation(self):
        """Ensure 'month' filter is required and strictly validated in YYYY-MM format."""
        self.client.force_authenticate(user=self.user1)

        # Missing month parameter
        response = self.client.get(self.summary_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("month", response.data)

        # Invalid formats
        invalid_months = ["2026-13", "2026-00", "26-06", "2026/06", "abc", "2026-6", "2026-06-25"]
        for month_val in invalid_months:
            response = self.client.get(f"{self.summary_url}?month={month_val}")
            self.assertEqual(
                response.status_code, 
                status.HTTP_400_BAD_REQUEST,
                f"Format '{month_val}' should be rejected as invalid."
            )
            self.assertIn("month", response.data)

    def test_monthly_summary_calculation(self):
        """Ensure monthly-summary aggregates correct spending, separated by user and category."""
        # Setup expenses for user1
        # June 2026
        Expense.objects.create(user=self.user1, category=self.u1_food, title="Food 1", amount=12.50, date="2026-06-01")
        Expense.objects.create(user=self.user1, category=self.u1_food, title="Food 2", amount=7.50, date="2026-06-15")
        Expense.objects.create(user=self.user1, category=self.u1_rent, title="Rent June", amount=800.00, date="2026-06-01")
        
        # May 2026 (Should be excluded)
        Expense.objects.create(user=self.user1, category=self.u1_food, title="May Food", amount=100.00, date="2026-05-20")

        # June 2026 - User2 (Should be excluded)
        Expense.objects.create(user=self.user2, category=self.u2_food, title="User 2 June Food", amount=999.00, date="2026-06-10")

        self.client.force_authenticate(user=self.user1)
        response = self.client.get(f"{self.summary_url}?month=2026-06")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Total for June 2026 should be 12.50 + 7.50 + 800.00 = 820.00
        self.assertEqual(response.data["month"], "2026-06")
        self.assertEqual(response.data["total_spending"], 820.00)
        
        # Breakdown checks
        by_category = response.data["by_category"]
        self.assertEqual(len(by_category), 2)
        self.assertEqual(by_category["Food"], 20.00)
        self.assertEqual(by_category["Rent"], 800.00)

