from rest_framework import serializers
from .models import Wishlist

class WishlistSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    product_discount_price = serializers.DecimalField(source='product.discount_price', max_digits=10, decimal_places=2, read_only=True)
    product_slug = serializers.CharField(source='product.slug', read_only=True)

    class Meta:
        model = Wishlist
        fields = ('id', 'product', 'product_name', 'product_price', 'product_discount_price', 'product_slug', 'created_at')
        read_only_fields = ('id', 'created_at')

    def validate(self, data):
        if not self.instance:
            user = self.context['request'].user
            product = data.get('product')
            if Wishlist.objects.filter(user=user, product=product).exists():
                raise serializers.ValidationError("This product is already in your wishlist.")
        return data
