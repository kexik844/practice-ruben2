from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from tickets.views import TicketCategoryViewSet, TicketViewSet
from tickets.auth import LoginView, RegisterView, MeView

router = DefaultRouter()
router.register('categories', TicketCategoryViewSet)
router.register('tickets', TicketViewSet, basename='ticket')

urlpatterns = [
    path('api/register/', RegisterView.as_view(), name='register'),
    path('api/token/', LoginView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/me/', MeView.as_view(), name='me'),
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
]
