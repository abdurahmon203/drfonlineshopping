from rest_framework import serializers
from .models import Cart, CartItem
from products.models import Product

class CartItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source='product.id', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    product_discount_price = serializers.DecimalField(source='product.discount_price', max_digits=10, decimal_places=2, read_only=True)
    product_slug = serializers.CharField(source='product.slug', read_only=True)
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ('id', 'product_id', 'product_name', 'product_price', 'product_discount_price', 'product_slug', 'quantity', 'subtotal')

    def get_subtotal(self, obj):
        price = obj.product.discount_price if obj.product.discount_price else obj.product.price
        return price * obj.quantity

class CartItemCreateUpdateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(default=1, min_value=1)

    def validate_product_id(self, value):
        try:
            product = Product.objects.get(id=value)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product does not exist.")
        if not product.is_available or product.stock <= 0:
            raise serializers.ValidationError("Product is currently unavailable or out of stock.")
        return value

    def validate(self, data):
        product = Product.objects.get(id=data['product_id'])
        quantity = data.get('quantity', 1)
        if product.stock < quantity:
            raise serializers.ValidationError({"quantity": f"Only {product.stock} items left in stock."})
        return data

class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Cart
        fields = ('id', 'items', 'total_price')
