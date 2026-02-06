from django.urls import path
from .views import *

urlpatterns = [
    path("clients", ClientCreateView.as_view()),
    path("admin/wallet/credit", WalletCreditView.as_view()),
    path("admin/wallet/debit", WalletDebitView.as_view()),
    path("orders", CreateOrderView.as_view()),
    path("orders/<int:order_id>", OrderDetailView.as_view()),
    path("wallet/balance", WalletBalanceView.as_view()),
]
