from rest_framework import serializers
from .models import Category, Product, ProductImage
from django.db.models import Avg

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'description', 'image', 'is_active', 'created_at')

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ('id', 'image')

class ProductImageUploadSerializer(serializers.Serializer):
    images = serializers.ListField(
        child=serializers.ImageField(allow_empty_file=False),
        allow_empty=False,
        help_text="Select multiple images to upload for the product."
    )

class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = (
            'id', 'category', 'category_name', 'name', 'slug', 'description', 
            'price', 'discount_price', 'stock', 'is_available', 'images', 
            'created_at', 'updated_at'
        )

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value

    def validate(self, data):
        price = data.get('price')
        discount_price = data.get('discount_price')
        if discount_price and price and discount_price >= price:
            raise serializers.ValidationError({"discount_price": "Discount price must be less than the regular price."})
        return data

class ProductDetailSerializer(ProductSerializer):
    category = CategorySerializer(read_only=True)
    average_rating = serializers.SerializerMethodField(read_only=True)
    total_reviews = serializers.SerializerMethodField(read_only=True)

    class Meta(ProductSerializer.Meta):
        fields = ProductSerializer.Meta.fields + ('average_rating', 'total_reviews')

    def get_average_rating(self, obj):
        # Avoid circular import issues or model check exceptions by using relationship directly
        # 'reviews' related_name is defined in reviews.models.Review
        try:
            avg = obj.reviews.aggregate(Avg('rating'))['rating__avg']
            return round(avg, 2) if avg is not None else 0.0
        except Exception:
            return 0.0

    def get_total_reviews(self, obj):
        try:
            return obj.reviews.count()
        except Exception:
            return 0
