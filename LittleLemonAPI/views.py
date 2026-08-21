from django.contrib.auth.models import Group, User
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Cart, Category, MenuItem, Order, OrderItem
from .permissions import IsDeliveryCrew, IsManager
from .serializers import (
    CartSerializer,
    CategorySerializer,
    MenuItemSerializer,
    OrderSerializer,
    UserSerializer,
)


class CategoriesView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    search_fields = ["title"]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated()]


class MenuItemsView(generics.ListCreateAPIView):
    queryset = MenuItem.objects.select_related("category").all()
    serializer_class = MenuItemSerializer
    filterset_fields = ["category", "featured"]
    search_fields = ["title", "category__title"]
    ordering_fields = ["price", "title"]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated()]


class MenuItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = MenuItem.objects.select_related("category").all()
    serializer_class = MenuItemSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsManager()]


class CartView(generics.ListCreateAPIView):
    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def delete(self, request, *args, **kwargs):
        Cart.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrdersView(generics.ListCreateAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.groups.filter(name="Manager").exists():
            return Order.objects.all()
        if user.groups.filter(name="Delivery crew").exists():
            return Order.objects.filter(delivery_crew=user)
        return Order.objects.filter(user=user)

    def create(self, request, *args, **kwargs):
        cart_items = Cart.objects.filter(user=request.user)
        if not cart_items.exists():
            return Response({"detail": "Cart is empty."}, status=status.HTTP_400_BAD_REQUEST)

        total = sum(item.price for item in cart_items)
        order = Order.objects.create(user=request.user, total=total)
        OrderItem.objects.bulk_create(
            [
                OrderItem(
                    order=order,
                    menuitem=item.menuitem,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    price=item.price,
                )
                for item in cart_items
            ]
        )
        cart_items.delete()
        serializer = self.get_serializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class OrderDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.all()

    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated()]

    def get_object(self):
        order = get_object_or_404(Order, pk=self.kwargs["pk"])
        user = self.request.user
        is_manager = user.groups.filter(name="Manager").exists()
        is_delivery_crew = user.groups.filter(name="Delivery crew").exists()
        if order.user != user and not is_manager and not (is_delivery_crew and order.delivery_crew == user):
            self.permission_denied(self.request)
        return order

    def update(self, request, *args, **kwargs):
        order = self.get_object()
        user = request.user
        is_manager = user.groups.filter(name="Manager").exists()
        is_delivery_crew = user.groups.filter(name="Delivery crew").exists()

        if is_manager:
            serializer = self.get_serializer(order, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

        if is_delivery_crew and order.delivery_crew == user:
            status_value = request.data.get("status")
            if status_value is None:
                return Response({"detail": "Only 'status' can be updated."}, status=status.HTTP_400_BAD_REQUEST)
            order.status = status_value
            order.save(update_fields=["status"])
            return Response(self.get_serializer(order).data)

        self.permission_denied(request)


class ManagerUsersView(generics.ListCreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsManager]
    queryset = User.objects.filter(groups__name="Manager")

    def create(self, request, *args, **kwargs):
        username = request.data.get("username")
        user = get_object_or_404(User, username=username)
        group, _ = Group.objects.get_or_create(name="Manager")
        user.groups.add(group)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class ManagerUserDetailView(APIView):
    permission_classes = [IsAuthenticated, IsManager]

    def delete(self, request, user_id):
        user = get_object_or_404(User, pk=user_id)
        group = get_object_or_404(Group, name="Manager")
        user.groups.remove(group)
        return Response(status=status.HTTP_204_NO_CONTENT)


class DeliveryCrewUsersView(generics.ListCreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsManager]
    queryset = User.objects.filter(groups__name="Delivery crew")

    def create(self, request, *args, **kwargs):
        username = request.data.get("username")
        user = get_object_or_404(User, username=username)
        group, _ = Group.objects.get_or_create(name="Delivery crew")
        user.groups.add(group)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class DeliveryCrewUserDetailView(APIView):
    permission_classes = [IsAuthenticated, IsManager]

    def delete(self, request, user_id):
        user = get_object_or_404(User, pk=user_id)
        group = get_object_or_404(Group, name="Delivery crew")
        user.groups.remove(group)
        return Response(status=status.HTTP_204_NO_CONTENT)
