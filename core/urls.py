# core/urls.py

from django.urls import path
from .views import (
    dac_simulation_view, home_view, register_view, login_view, logout_view,
    BenhNhanListView, BenhNhanDetailView, BenhNhanCreateView, 
    BenhNhanUpdateView, BenhNhanDeleteView,
    benhnhan_list_db_view, benhnhan_detail_db_view, benhnhan_create_db_view,
    benhnhan_update_db_view, benhnhan_delete_db_view,
    HoSoBenhAnListView, HoSoBenhAnCreateView, HoSoBenhAnDetailView, session_management_view
)

urlpatterns = [
    # URL cho trang chủ
    path('', home_view, name='home'),
    path('register/', register_view, name='register'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),

    # URLs cho quản lý bệnh nhân
    path('benhnhan/', BenhNhanListView.as_view(), name='benhnhan_list'),
    path('benhnhan/new/', BenhNhanCreateView.as_view(), name='benhnhan_new'),
    path('benhnhan/<int:pk>/', BenhNhanDetailView.as_view(), name='benhnhan_detail'),
    path('benhnhan/<int:pk>/edit/', BenhNhanUpdateView.as_view(), name='benhnhan_edit'),
    path('benhnhan/<int:pk>/delete/', BenhNhanDeleteView.as_view(), name='benhnhan_delete'),

    # --- URLs MỚI cho Mã hóa mức Cơ sở dữ liệu ---
    path('db/benhnhan/', benhnhan_list_db_view, name='benhnhan_list_db'),
    path('db/benhnhan/new/', benhnhan_create_db_view, name='benhnhan_new_db'),
    path('db/benhnhan/<int:pk>/', benhnhan_detail_db_view, name='benhnhan_detail_db'),
    path('db/benhnhan/<int:pk>/edit/', benhnhan_update_db_view, name='benhnhan_edit_db'),
    path('db/benhnhan/<int:pk>/delete/', benhnhan_delete_db_view, name='benhnhan_delete_db'),

    path('hoso/', HoSoBenhAnListView.as_view(), name='hoso_list'),
    path('hoso/new/', HoSoBenhAnCreateView.as_view(), name='hoso_new'),
    path('hoso/<int:pk>/', HoSoBenhAnDetailView.as_view(), name='hoso_detail'),

    path('sessions/', session_management_view, name='session_management'),

    path('dac-simulation/', dac_simulation_view, name='dac_simulation'),
]