from django.contrib import admin
from .models import *

admin.site.register(Client)
admin.site.register(Wallet)
admin.site.register(WalletTransaction)
admin.site.register(Order)
