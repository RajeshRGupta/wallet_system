import requests
from decimal import Decimal
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import *
from .serializers import *


class ClientCreateView(APIView):
    def post(self, request):
        serializer = ClientSerializer(data=request.data)

        if serializer.is_valid():
            client = serializer.save()

            # create wallet automatically
            Wallet.objects.create(client=client)

            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)

class WalletCreditView(APIView):
    def post(self, request):
        serializer = CreditDebitSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        client_id = serializer.validated_data["client_id"]
        amount = serializer.validated_data["amount"]

        try:
            client = Client.objects.get(id=client_id)
            
        except Client.DoesNotExist:
            return Response({"error": "Client not found"}, status=404)

        wallet, _ = Wallet.objects.get_or_create(client=client)
        
        

        with transaction.atomic():
            wallet = Wallet.objects.select_for_update().get(client=client)

            if wallet.balance < amount:
                return Response({"error": "Insufficient balance"}, status=400)
            
            wallet.balance += Decimal(amount)
            wallet.save()

            WalletTransaction.objects.create(
                wallet=wallet,
                type=WalletTransaction.CREDIT,
                amount=amount,
            )

        return Response(
            {"message": "Wallet credited successfully"},
            status=status.HTTP_200_OK,
        )


class WalletDebitView(APIView):
    def post(self, request):
        serializer = CreditDebitSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        client_id = serializer.validated_data["client_id"]
        amount = serializer.validated_data["amount"]

        try:
            client = Client.objects.get(id=client_id)
        except Client.DoesNotExist:
            return Response({"error": "Client not found"}, status=404)

        wallet, _ = Wallet.objects.get_or_create(client=client)

        if wallet.balance < amount:
            return Response(
                {"error": "Insufficient wallet balance"},
                status=400,
            )

        with transaction.atomic():
            wallet = Wallet.objects.select_for_update().get(client=client)

            if wallet.balance < amount:
                return Response({"error": "Insufficient balance"}, status=400)
            wallet.balance -= amount
            wallet.save()

            WalletTransaction.objects.create(
                wallet=wallet,
                type=WalletTransaction.DEBIT,
                amount=amount,
            )

        return Response(
            {"message": "Wallet debited successfully"},
            status=200,
        )
        
        
class CreateOrderView(APIView):
    def post(self, request):
        client_id = request.headers.get("client-id")

        if not client_id:
            return Response(
                {"error": "client-id header required"},
                status=400
            )

        serializer = OrderCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        amount = serializer.validated_data["amount"]

        try:
            client = Client.objects.get(id=client_id)
        except Client.DoesNotExist:
            return Response({"error": "Client not found"}, status=404)

        wallet, _ = Wallet.objects.get_or_create(client=client)

        if wallet.balance < amount:
            return Response(
                {"error": "Insufficient balance"},
                status=400,
            )

        # ---- Atomic transaction ----
        with transaction.atomic():
            wallet = Wallet.objects.select_for_update().get(client=client)

            if wallet.balance < amount:
                return Response({"error": "Insufficient balance"}, status=400)
            
            wallet.balance -= amount
            wallet.save()

            WalletTransaction.objects.create(
                wallet=wallet,
                type=WalletTransaction.DEBIT,
                amount=amount,
            )

            order = Order.objects.create(
                client=client,
                amount=amount,
            )

        # ---- Fulfillment API call ----
        response = requests.post(
            "https://jsonplaceholder.typicode.com/posts",
            json={
                "userId": client_id,
                "title": str(order.id),
            },
        )

        fulfillment_id = None

        if response.status_code in [200, 201]:
            fulfillment_id = response.json().get("id")

            order.fulfillment_id = fulfillment_id
            order.status = Order.SUCCESS
            order.save()

        return Response(OrderSerializer(order).data)


class OrderDetailView(APIView):
    def get(self, request, order_id):
        client_id = request.headers.get("client-id")

        if not client_id:
            return Response(
                {"error": "client-id header required"},
                status=400
            )

        try:
            order = Order.objects.get(id=order_id, client_id=client_id)
        except Order.DoesNotExist:
            return Response(
                {"error": "Order not found"},
                status=404
            )

        return Response(OrderSerializer(order).data)


class WalletBalanceView(APIView):
    def get(self, request):
        client_id = request.headers.get("client-id")

        if not client_id:
            return Response(
                {"error": "client-id header required"},
                status=400,
            )

        try:
            client = Client.objects.get(id=client_id)
        except Client.DoesNotExist:
            return Response({"error": "Client not found"}, status=404)

        wallet, _ = Wallet.objects.get_or_create(client=client)

        return Response({
            "client_id": client_id,
            "balance": wallet.balance
        })

