# core/models.py

from django.db import models
from django.contrib.auth.models import AbstractUser

# Ghi chú:
# Chúng ta kế thừa từ AbstractUser của Django để tận dụng hệ thống
# xác thực, quản lý quyền, và xử lý mật khẩu mạnh mẽ có sẵn.
# Chúng ta chỉ cần thêm các trường mà chúng ta muốn.
class NhanVien(AbstractUser):
    # Định nghĩa các lựa chọn cho chức vụ
    class ChucVu(models.TextChoices):
        QUAN_TRI_VIEN = 'QuanTriVien', 'Quản Trị Viên'
        BAC_SI = 'BacSi', 'Bác Sĩ'

    # Trường ChucVu sử dụng các lựa chọn đã định nghĩa ở trên
    chuc_vu = models.CharField(
        max_length=20,
        choices=ChucVu.choices,
        default=ChucVu.BAC_SI,
        verbose_name='Chức Vụ'
    )
    # Trường PublicKey để lưu khóa công khai, dùng cho các yêu cầu sau
    public_key = models.TextField(
        null=True, # Có thể không có giá trị
        blank=True, # Có thể để trống trong form
        verbose_name='Khóa Công Khai'
    )
    
    # Định nghĩa tên bảng trong CSDL Oracle
    class Meta:
        db_table = 'NHANVIEN'
        verbose_name = 'Nhân Viên'
        verbose_name_plural = 'Nhân Viên'

    def __str__(self):
        return self.username

# Model cho Bệnh Nhân
class BenhNhan(models.Model):
    id_benh_nhan = models.AutoField(primary_key=True, verbose_name='ID Bệnh Nhân')
    ho_ten = models.CharField(max_length=100, verbose_name='Họ Tên')
    ngay_sinh = models.DateField(verbose_name='Ngày Sinh')
    dia_chi = models.CharField(max_length=255, verbose_name='Địa Chỉ')
    so_dien_thoai = models.CharField(max_length=15, verbose_name='Số Điện Thoại')
    
    # Trường này sẽ được mã hóa ở mức ứng dụng sau này
    so_cmnd = models.CharField(max_length=512, verbose_name='Số CMND/CCCD (mã hóa)')

    # Định nghĩa tên bảng trong CSDL Oracle
    class Meta:
        db_table = '"BENHNHAN"'
        verbose_name = 'Bệnh Nhân'
        verbose_name_plural = 'Bệnh Nhân'
    
    def __str__(self):
        return self.ho_ten
    
class HoSoBenhAn(models.Model):
    id_ho_so = models.AutoField(primary_key=True)
    # Quan hệ một-nhiều với BenhNhan và NhanVien
    benh_nhan = models.ForeignKey(BenhNhan, on_delete=models.CASCADE, verbose_name='Bệnh Nhân')
    bac_si = models.ForeignKey(NhanVien, on_delete=models.SET_NULL, null=True, verbose_name='Bác Sĩ Phụ Trách')
    ngay_kham = models.DateTimeField(auto_now_add=True, verbose_name='Ngày Khám')
    trieu_chung = models.TextField(verbose_name='Triệu Chứng')
    
    # Trường này sẽ được mã hóa bất đối xứng
    chan_doan = models.TextField(verbose_name='Chẩn Đoán (mã hóa)')

    chi_tiet_dieu_tri = models.TextField(verbose_name='Chi Tiết Điều Trị (mã hóa lai)', null=True, blank=True)

    class Meta:
        db_table = 'HOSOBENHAN'
        verbose_name = 'Hồ Sơ Bệnh Án'
        verbose_name_plural = 'Hồ Sơ Bệnh Án'

    def __str__(self):
        return f"Hồ sơ ngày {self.ngay_kham.strftime('%d-%m-%Y')} của {self.benh_nhan.ho_ten}"    