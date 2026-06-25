import re
from django.db.models import Sum
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from .models import Category, Expense
from .serializers import CategorySerializer, ExpenseSerializer

class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user).order_by('name')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Expense.objects.filter(user=self.request.user).order_by('-date')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'], url_path='monthly-summary')
    def monthly_summary(self, request):
        month = request.query_params.get('month')
        if not month:
            raise ValidationError({"month": "The 'month' query parameter is required."})
        
        # Validate format YYYY-MM
        if not re.match(r'^\d{4}-(0[1-9]|1[0-2])$', month):
            raise ValidationError({"month": "The 'month' query parameter must be in YYYY-MM format."})
        
        # Split year and month
        year_str, month_str = month.split('-')
        year = int(year_str)
        month_num = int(month_str)

        # Filter expenses for this user and month
        expenses = self.get_queryset().filter(date__year=year, date__month=month_num)

        # Calculate totals
        total_spending = expenses.aggregate(total=Sum('amount'))['total'] or 0.00
        total_spending = round(float(total_spending), 2)

        # Calculate breakdown by category
        breakdown = expenses.values('category__name').annotate(total_amount=Sum('amount')).order_by()
        by_category = {
            item['category__name']: round(float(item['total_amount']), 2)
            for item in breakdown
        }

        return Response({
            "month": month,
            "total_spending": total_spending,
            "by_category": by_category
        }, status=status.HTTP_200_OK)

