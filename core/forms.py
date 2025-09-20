# core/forms.py

from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import NhanVien
from .models import BenhNhan, NhanVien
from .models import HoSoBenhAn

# Ghi chú:
# Chúng ta tạo một form đăng ký riêng kế thừa từ UserCreationForm.
# Điều này giúp chúng ta tận dụng được cơ chế kiểm tra mật khẩu mạnh
# (ví dụ: mật khẩu không được quá phổ biến, phải có cả chữ và số...)
# và tự động hash mật khẩu trước khi lưu vào CSDL.
class RegistrationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        # Sử dụng model NhanVien tùy chỉnh của chúng ta
        model = NhanVien
        # Các trường sẽ hiển thị trên form đăng ký
        fields = ('username', 'first_name', 'last_name', 'email', 'chuc_vu')

# Ghi chú:
# Form đăng nhập này là một form bình thường, không phải ModelForm,
# vì nó không tương tác trực tiếp với việc tạo hay sửa model.
# Nhiệm vụ của nó chỉ là thu thập dữ liệu để xác thực.
class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tên đăng nhập'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Mật khẩu'})
    )

# Form để thêm/sửa bệnh nhân
class BenhNhanForm(forms.ModelForm):
    class Meta:
        model = BenhNhan
        # Liệt kê các trường sẽ hiển thị trên form
        fields = ['ho_ten', 'ngay_sinh', 'dia_chi', 'so_dien_thoai', 'so_cmnd']
        # Thêm widget để có giao diện đẹp hơn
        widgets = {
            'ho_ten': forms.TextInput(attrs={'class': 'form-control'}),
            'ngay_sinh': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'dia_chi': forms.TextInput(attrs={'class': 'form-control'}),
            'so_dien_thoai': forms.TextInput(attrs={'class': 'form-control'}),
            'so_cmnd': forms.TextInput(attrs={'class': 'form-control'}),
        }    

class HoSoBenhAnForm(forms.ModelForm):
    class Meta:
        model = HoSoBenhAn
        fields = ['benh_nhan', 'trieu_chung', 'chan_doan', 'chi_tiet_dieu_tri']
        widgets = {
            'benh_nhan': forms.Select(attrs={'class': 'form-control'}),
            'trieu_chung': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'chan_doan': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            # Widget cho trường mới
            'chi_tiet_dieu_tri': forms.Textarea(attrs={'class': 'form-control', 'rows': 6}),
        }        