from rest_framework import viewsets, status, exceptions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiResponse

from .models import Order
from .serializers import (
    OrderSerializer,
    OrderCreateSerializer,
    AssignCourierSerializer,
    UpdateOrderStatusSerializer
)
from common.permissions import IsAdminRole, IsCourierRole

@extend_schema_view(
    list=extend_schema(tags=["ORDERS"], summary="List Orders", description="Retrieve a list of orders. Users see their own. Couriers see assigned. Admins see all."),
    retrieve=extend_schema(tags=["ORDERS"], summary="Retrieve Order", description="Retrieve details of a specific order."),
    update=extend_schema(tags=["ORDERS"], summary="Update Order", description="Fully update an order."),
    partial_update=extend_schema(tags=["ORDERS"], summary="Partial Update Order", description="Partially update an order."),
    destroy=extend_schema(tags=["ORDERS"], summary="Delete Order", description="Delete an order.")
)
class OrderViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Order.objects.all().prefetch_related('items__product').select_related('user', 'courier')
        
        if user.role == 'ADMIN':
            return queryset
        elif user.role == 'COURIER':
            return queryset.filter(courier=user)
        else:
            return queryset.filter(user=user)

    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        elif self.action == 'assign_courier':
            return AssignCourierSerializer
        elif self.action == 'update_status':
            return UpdateOrderStatusSerializer
        return OrderSerializer

    @extend_schema(
        tags=["ORDERS"],
        request=OrderCreateSerializer,
        responses={201: OrderSerializer},
        summary="Create an order from cart",
        description="Creates a new order using the current items in the user's cart, calculates pricing, decreases stock, and empties the cart."
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        tags=["ORDERS"],
        request=AssignCourierSerializer,
        responses={200: OrderSerializer},
        summary="Assign a courier to an order",
        description="Allows admins to assign a Courier user to the order and updates order status to CONFIRMED."
    )
    @action(detail=True, methods=['post'], url_path='assign-courier', permission_classes=[IsAuthenticated, IsAdminRole])
    def assign_courier(self, request, pk=None):
        order = self.get_object()
        serializer = AssignCourierSerializer(order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["ORDERS"],
        request=UpdateOrderStatusSerializer,
        responses={200: OrderSerializer},
        summary="Update the status of an order",
        description="Allows admins or the assigned courier to update the order delivery status (e.g. PROCESSING, SHIPPED, DELIVERED)."
    )
    @action(detail=True, methods=['patch'], url_path='update-status')
    def update_status(self, request, pk=None):
        order = self.get_object()
        user = request.user

        # Permission check: Admin can update any. Courier can only update if assigned.
        if user.role != 'ADMIN' and (user.role != 'COURIER' or order.courier != user):
            raise exceptions.PermissionDenied("You do not have permission to update this order's status.")

        serializer = UpdateOrderStatusSerializer(order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)
