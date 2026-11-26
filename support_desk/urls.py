from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from tickets.views import TicketCategoryViewSet, TicketViewSet

router = DefaultRouter()
router.register('categories', TicketCategoryViewSet)
router.register('tickets', TicketViewSet, basename='ticket')
urlpatterns = [path('admin/', admin.site.urls), path('api/', include(router.urls)), path('api-auth/', include('rest_framework.urls'))]
