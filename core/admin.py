# core/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import NhanVien, BenhNhan

# Tùy chỉnh cách hiển thị model NhanVien trong trang Admin
class NhanVienAdmin(UserAdmin):
    # Thêm các trường tùy chỉnh vào màn hình tạo/sửa user
    fieldsets = UserAdmin.fieldsets + (
        ('Thông Tin Bổ Sung', {'fields': ('chuc_vu', 'public_key')}),
    )
    # Thêm các trường tùy chỉnh vào danh sách user
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'chuc_vu')

# Đăng ký model BenhNhan với trang admin
@admin.register(BenhNhan)
class BenhNhanAdmin(admin.ModelAdmin):
    list_display = ('id_benh_nhan', 'ho_ten', 'ngay_sinh', 'so_dien_thoai')
    search_fields = ('ho_ten', 'so_dien_thoai')

# Đăng ký model NhanVien tùy chỉnh
admin.site.register(NhanVien, NhanVienAdmin)