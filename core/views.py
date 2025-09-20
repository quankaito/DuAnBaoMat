# core/views.py

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from .forms import RegistrationForm, LoginForm, BenhNhanForm, HoSoBenhAnForm
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from .models import BenhNhan, HoSoBenhAn
from .utils import encrypt_data, decrypt_data, asymmetric_encrypt, asymmetric_decrypt, asymmetric_encrypt, asymmetric_decrypt, hybrid_encrypt, hybrid_decrypt # Import hàm mã hóa
from django.db import connection
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
import os
from django.conf import settings
import oracledb
from django.contrib.sessions.models import Session
from django.contrib.auth.models import User
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db import connection, DatabaseError

# Giữ lại view trang chủ đã có
def home_view(request):
    return render(request, 'home.html')

# View cho chức năng Đăng ký
def register_view(request):
    # Nếu người dùng đã đăng nhập, chuyển hướng họ về trang chủ
    if request.user.is_authenticated:
        return redirect('home')

    # Nếu request là POST (người dùng đã submit form)
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save() # Lưu thông tin người dùng mới vào CSDL
            username = form.cleaned_data.get('username')
            messages.success(request, f'Tài khoản {username} đã được tạo thành công! Vui lòng đăng nhập.')
            return redirect('login') # Chuyển hướng đến trang đăng nhập
    # Nếu request là GET (người dùng mới truy cập trang)
    else:
        form = RegistrationForm()
    
    return render(request, 'register.html', {'form': form})

# View cho chức năng Đăng nhập
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)

                # --- TỰ ĐỘNG TẠO RSA KEY ---
                if not user.public_key:
                    # Sinh cặp khóa RSA 2048-bit
                    private_key = rsa.generate_private_key(
                        public_exponent=65537,
                        key_size=2048,
                    )

                    # Private key (PEM)
                    pem_private_key = private_key.private_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PrivateFormat.PKCS8,
                        encryption_algorithm=serialization.NoEncryption()
                    )

                    # Public key (PEM)
                    public_key = private_key.public_key()
                    pem_public_key = public_key.public_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PublicFormat.SubjectPublicKeyInfo
                    )

                    # Lưu public key vào DB
                    user.public_key = pem_public_key.decode('utf-8')
                    user.save()

                    # Lưu private key vào file
                    keys_dir = os.path.join(settings.BASE_DIR, 'private_keys')
                    os.makedirs(keys_dir, exist_ok=True)
                    private_key_path = os.path.join(keys_dir, f'{user.username}_private_key.pem')
                    with open(private_key_path, 'wb') as f:
                        f.write(pem_private_key)

                return redirect('home')
            else:
                messages.error(request, 'Tên đăng nhập hoặc mật khẩu không đúng.')
    else:
        form = LoginForm()
        
    return render(request, 'login.html', {'form': form})

# View cho chức năng Đăng xuất
def logout_view(request):
    logout(request) # Xóa session của người dùng
    messages.info(request, 'Bạn đã đăng xuất thành công.')
    return redirect('home') # Chuyển hướng về trang chủ

# --- CRUD cho Bệnh Nhân ---
# LoginRequiredMixin yêu cầu người dùng phải đăng nhập mới xem được trang này

# Chức năng 1: Xem danh sách Bệnh nhân (Read List)
class BenhNhanListView(LoginRequiredMixin, ListView):
    model = BenhNhan
    template_name = 'benhnhan/list.html' # Sẽ tạo file này sau
    context_object_name = 'benhnhan_list'

# Chức năng 2: Xem chi tiết Bệnh nhân (Read Detail) -> CÓ GIẢI MÃ
class BenhNhanDetailView(LoginRequiredMixin, DetailView):
    model = BenhNhan
    template_name = 'benhnhan/detail.html'

    def get_object(self, queryset=None):
        # Lấy đối tượng bệnh nhân gốc
        obj = super().get_object(queryset)
        # Giải mã số CMND trước khi gửi đến template
        obj.so_cmnd_decrypted = decrypt_data(obj.so_cmnd)
        return obj

# Chức năng 3: Thêm mới Bệnh nhân (Create) -> CÓ MÃ HÓA
class BenhNhanCreateView(LoginRequiredMixin, CreateView):
    model = BenhNhan
    form_class = BenhNhanForm
    template_name = 'benhnhan/form.html'
    success_url = reverse_lazy('benhnhan_list')

    def form_valid(self, form):
        # Lấy instance của bệnh nhân nhưng chưa lưu vào CSDL
        benhnhan = form.save(commit=False)
        # Mã hóa số CMND
        benhnhan.so_cmnd = encrypt_data(form.cleaned_data['so_cmnd'])
        # Lưu vào CSDL
        benhnhan.save()
        return super().form_valid(form)

# Chức năng 4: Cập nhật Bệnh nhân (Update) -> CÓ MÃ HÓA
class BenhNhanUpdateView(LoginRequiredMixin, UpdateView):
    model = BenhNhan
    form_class = BenhNhanForm
    template_name = 'benhnhan/form.html'
    success_url = reverse_lazy('benhnhan_list')

    def form_valid(self, form):
        benhnhan = form.save(commit=False)
        benhnhan.so_cmnd = encrypt_data(form.cleaned_data['so_cmnd'])
        benhnhan.save()
        return super().form_valid(form)

# Chức năng 5: Xóa Bệnh nhân (Delete)
class BenhNhanDeleteView(LoginRequiredMixin, DeleteView):
    model = BenhNhan
    template_name = 'benhnhan/confirm_delete.html'
    success_url = reverse_lazy('benhnhan_list')

# --- CRUD Bệnh Nhân sử dụng Thủ tục/Hàm trong Oracle (Mức CSDL) ---

# Ghi chú:
# Để phân biệt, các view này sẽ là Function-Based Views (thay vì Class-Based Views)
# và chúng ta sẽ không dùng ORM (.save(), .delete()) nữa, mà gọi thẳng vào CSDL.

from django.contrib.auth.decorators import login_required

# Chức năng 1: Xem danh sách (Tương tự view cũ)
@login_required
def benhnhan_list_db_view(request):
    benhnhan_list = BenhNhan.objects.all().order_by('id_benh_nhan')
    return render(request, 'benhnhan/list_db.html', {'benhnhan_list': benhnhan_list})


# Chức năng 2: Xem chi tiết -> GỌI HÀM DECRYPT_CMND CỦA ORACLE
@login_required
def benhnhan_detail_db_view(request, pk):
    benhnhan = BenhNhan.objects.get(pk=pk)
    decrypted_cmnd = ""
    # Mở một kết nối CSDL
    with connection.cursor() as cursor:
        # Gọi hàm DECRYPT_CMND từ package và lấy giá trị trả về
        decrypted_cmnd = cursor.callfunc('PKG_BENHNHAN_SECURE.DECRYPT_CMND', str, [benhnhan.pk])
    
    context = {
        'object': benhnhan,
        'decrypted_cmnd': decrypted_cmnd
    }
    return render(request, 'benhnhan/detail_db.html', context)


# Chức năng 3: Thêm mới -> GỌI THỦ TỤC ADD_BENHNHAN CỦA ORACLE
@login_required
def benhnhan_create_db_view(request):
    if request.method == 'POST':
        form = BenhNhanForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            # Mở kết nối và gọi thủ tục
            with connection.cursor() as cursor:
                cursor.callproc('PKG_BENHNHAN_SECURE.ADD_BENHNHAN', [
                    data['ho_ten'],
                    data['ngay_sinh'].strftime('%Y-%m-%d'), # Định dạng ngày tháng
                    data['dia_chi'],
                    data['so_dien_thoai'],
                    data['so_cmnd'] # Gửi thẳng CMND gốc, Oracle sẽ tự mã hóa
                ])
            messages.success(request, 'Đã thêm bệnh nhân thành công bằng thủ tục CSDL.')
            return redirect('benhnhan_list_db')
    else:
        form = BenhNhanForm()
    
    return render(request, 'benhnhan/form_db.html', {'form': form})


# Chức năng 4: Cập nhật -> GỌI THỦ TỤC UPDATE_BENHNHAN CỦA ORACLE
@login_required
def benhnhan_update_db_view(request, pk):
    benhnhan = BenhNhan.objects.get(pk=pk)
    if request.method == 'POST':
        form = BenhNhanForm(request.POST, instance=benhnhan)
        if form.is_valid():
            data = form.cleaned_data
            with connection.cursor() as cursor:
                cursor.callproc('PKG_BENHNHAN_SECURE.UPDATE_BENHNHAN', [
                    benhnhan.pk,
                    data['ho_ten'],
                    data['ngay_sinh'].strftime('%Y-%m-%d'),
                    data['dia_chi'],
                    data['so_dien_thoai'],
                    data['so_cmnd']
                ])
            messages.success(request, 'Đã cập nhật bệnh nhân thành công bằng thủ tục CSDL.')
            return redirect('benhnhan_list_db')
    else:
        # Khi GET, ta cần giải mã CMND để hiển thị trên form
        with connection.cursor() as cursor:
            decrypted_cmnd = cursor.callfunc('PKG_BENHNHAN_SECURE.DECRYPT_CMND', str, [benhnhan.pk])
        # Gán giá trị đã giải mã vào instance để form hiển thị
        benhnhan.so_cmnd = decrypted_cmnd
        form = BenhNhanForm(instance=benhnhan)

    return render(request, 'benhnhan/form_db.html', {'form': form, 'object': benhnhan})


# Chức năng 5: Xóa -> GỌI THỦ TỤC DELETE_BENHNHAN CỦA ORACLE
@login_required
def benhnhan_delete_db_view(request, pk):
    benhnhan = BenhNhan.objects.get(pk=pk)
    if request.method == 'POST':
        with connection.cursor() as cursor:
            cursor.callproc('PKG_BENHNHAN_SECURE.DELETE_BENHNHAN', [benhnhan.pk])
        messages.success(request, 'Đã xóa bệnh nhân thành công bằng thủ tục CSDL.')
        return redirect('benhnhan_list_db')
        
    return render(request, 'benhnhan/confirm_delete_db.html', {'object': benhnhan})

class HoSoBenhAnListView(LoginRequiredMixin, ListView):
    model = HoSoBenhAn
    template_name = 'hoso/list.html'
    context_object_name = 'hoso_list'

class HoSoBenhAnCreateView(LoginRequiredMixin, CreateView):
    model = HoSoBenhAn
    form_class = HoSoBenhAnForm
    template_name = 'hoso/form.html'
    success_url = reverse_lazy('hoso_list')

    def form_valid(self, form):
        form.instance.bac_si = self.request.user
        if not self.request.user.public_key:
            messages.error(self.request, "Lỗi: Bác sĩ chưa có khóa công khai. Vui lòng tạo khóa.")
            return super().form_invalid(form)

        # Mã hóa bất đối xứng cho Chẩn đoán (như cũ)
        plain_chan_doan = form.cleaned_data['chan_doan']
        form.instance.chan_doan = asymmetric_encrypt(plain_chan_doan, self.request.user.public_key)

        # MÃ HÓA LAI cho Chi Tiết Điều Trị
        plain_dieu_tri = form.cleaned_data['chi_tiet_dieu_tri']
        form.instance.chi_tiet_dieu_tri = hybrid_encrypt(plain_dieu_tri, self.request.user.public_key)

        return super().form_valid(form)

class HoSoBenhAnDetailView(LoginRequiredMixin, DetailView):
    model = HoSoBenhAn
    template_name = 'hoso/detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        username = self.request.user.username
        
        # Giải mã bất đối xứng (như cũ)
        context['decrypted_chan_doan'] = asymmetric_decrypt(self.object.chan_doan, username)
        
        # GIẢI MÃ LAI
        context['decrypted_dieu_tri'] = hybrid_decrypt(self.object.chi_tiet_dieu_tri, username)
        
        return context

@login_required
def session_management_view(request):
    if not request.user.is_superuser:
        messages.error(request, "Bạn không có quyền truy cập trang này.")
        return redirect('home')

    # --- Kill Oracle Session ---
    if request.method == 'POST' and 'sid' in request.POST:
        sid = int(request.POST.get('sid'))
        serial = int(request.POST.get('serial'))
        try:
            with connection.cursor() as cursor:
                cursor.callproc('PKG_SESSION_MANAGEMENT.KILL_SESSION', [sid, serial])
            messages.success(request, f"Đã gửi yêu cầu hủy Oracle session {sid},{serial}.")
        except DatabaseError:
            messages.warning(request, f"Oracle session {sid},{serial} không còn tồn tại.")
        return redirect('session_management')

    # --- Kill Django Session ---
    if request.method == 'POST' and 'session_key' in request.POST:
        session_key = request.POST.get('session_key')
        Session.objects.filter(session_key=session_key).delete()
        messages.success(request, f"Đã hủy Django session {session_key}.")
        return redirect('session_management')

    # --- Lấy Oracle Sessions ---
    oracle_sessions = []
    with connection.cursor() as cursor:
        ref_cursor = cursor.callfunc('PKG_SESSION_MANAGEMENT.GET_ACTIVE_SESSIONS', oracledb.CURSOR)
        columns = [col[0].replace('#', '_') for col in ref_cursor.description]
        for row in ref_cursor:
            oracle_sessions.append(dict(zip(columns, row)))

    # --- Lấy Django Sessions ---
    User = get_user_model()
    django_sessions = []
    sessions = Session.objects.filter(expire_date__gte=timezone.now())
    for s in sessions:
        data = s.get_decoded()
        uid = data.get('_auth_user_id')
        if uid:
            try:
                user = User.objects.get(id=uid)
                django_sessions.append({
                    'username': user.username,
                    'last_login': user.last_login,
                    'session_key': s.session_key,
                })
            except User.DoesNotExist:
                pass

    return render(request, 'session_management.html', {
        'oracle_sessions': oracle_sessions,
        'django_sessions': django_sessions
    })

@login_required
def dac_simulation_view(request):
    if not request.user.is_superuser:
        messages.error(request, "Bạn không có quyền truy cập trang này.")
        return redirect('home')

    context = {'roles': ['BACSI_TRUONGKHOA', 'NGHIENCUUVIEN']}
    
    if request.method == 'POST':
        role = request.POST.get('role')
        query = ""
        results = []
        error = None
        
        # Cảnh báo: Mật khẩu hardcode chỉ dành cho mục đích demo.
        # Trong thực tế, cần dùng các giải pháp an toàn hơn.
        passwords = {
            'BACSI_TRUONGKHOA': '1703',
            'NGHIENCUUVIEN': '1703'
        }

        if role in passwords:
            try:
                dsn = settings.DATABASES['default']['NAME']
                conn = oracledb.connect(
                    user=role,
                    password=passwords[role],
                    dsn=dsn
                )
                cursor = conn.cursor()

                if role == 'BACSI_TRUONGKHOA':
                    query = "SELECT ID_HO_SO, BENH_NHAN_ID, BAC_SI_ID, CHAN_DOAN FROM benhan_dientu.HOSOBENHAN FETCH FIRST 5 ROWS ONLY"
                elif role == 'NGHIENCUUVIEN':
                    query = "SELECT * FROM benhan_dientu.V_ANONYMIZED_RECORDS FETCH FIRST 5 ROWS ONLY"
                    # query = "SELECT * FROM django_user.HOSOBENHAN FETCH FIRST 5 ROWS ONLY" # Cố tình truy cập bảng gốc

                cursor.execute(query)
                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()

                def convert_row(columns, row):
                    data = {}
                    for col, val in zip(columns, row):
                        if hasattr(val, 'read'):  # nếu là LOB
                            data[col] = val.read()
                        else:
                            data[col] = val
                    return data

                results = [convert_row(columns, row) for row in rows]

                cursor.close()
                conn.close()

            except oracledb.DatabaseError as e:
                error = f"Lỗi CSDL: {e}"
            except Exception as e:
                error = f"Lỗi không xác định: {e}"

        context['selected_role'] = role
        context['query'] = query
        context['results'] = results
        context['error'] = error

    return render(request, 'dac_simulation.html', context)