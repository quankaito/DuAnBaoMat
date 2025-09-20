# benhan_dientu/urls.py
from django.contrib import admin
from django.urls import path, include # Nhớ thêm include

urlpatterns = [
    path('admin/', admin.site.urls),
    # Tất cả các URL từ app 'core' sẽ bắt đầu từ đây
    path('', include('core.urls')),
]