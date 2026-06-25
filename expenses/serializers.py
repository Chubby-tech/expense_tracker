# pyrefly: ignore [missing-import]
from rest_framework import serializers
# pyrefly: ignore [missing-module]
from .models import Category, Expense

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']

    def create(self, validated_data):
        # Automatically assign the logged-in user as the category owner
        request = self.context.get('request')
        validated_data['user'] = request.user
        return super().create(validated_data)


class ExpenseSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')

    class Meta:
        model = Expense
        fields = ['id', 'category', 'category_name', 'title', 'amount', 'date', 'description']

    def validate(self, attrs):
        request = self.context.get('request')
        if request and request.user:
            user = request.user
            category = attrs.get('category')
            # Check ownership on create or update when category is provided
            if category and category.user != user:
                raise serializers.ValidationError({
                    "category": "This category does not belong to you."
                })
        return attrs
