# core/utils.py
from django.conf import settings
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
import os
import json
from cryptography.fernet import Fernet

# Khởi tạo Fernet với khóa từ settings
f = Fernet(settings.FERNET_KEY)

def encrypt_data(data):
    """Mã hóa một chuỗi (str) và trả về chuỗi đã mã hóa."""
    if not data:
        return None
    # Chuyển chuỗi thành bytes, mã hóa, rồi chuyển lại thành chuỗi để lưu vào CSDL
    return f.encrypt(data.encode()).decode()

def decrypt_data(encrypted_data):
    """Giải mã một chuỗi và trả về chuỗi gốc."""
    if not encrypted_data:
        return None
    try:
        # Chuyển chuỗi mã hóa thành bytes, giải mã, rồi chuyển lại thành chuỗi
        return f.decrypt(encrypted_data.encode()).decode()
    except Exception:
        # Nếu có lỗi (ví dụ dữ liệu không phải là dạng đã mã hóa) thì trả về chính nó
        return encrypted_data
    
def asymmetric_encrypt(data, public_key_pem):
    """Mã hóa dữ liệu bằng public key."""
    public_key = serialization.load_pem_public_key(
        public_key_pem.encode('utf-8')
    )
    encrypted_data = public_key.encrypt(
        data.encode('utf-8'),
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    # Trả về dạng base64 để dễ lưu trong CSDL
    import base64
    return base64.b64encode(encrypted_data).decode('utf-8')

def asymmetric_decrypt(encrypted_data_b64, username):
    """Giải mã dữ liệu bằng private key lưu trong file."""
    try:
        # Lấy đường dẫn file private key
        private_key_path = os.path.join(settings.BASE_DIR, 'private_keys', f'{username}_private_key.pem')
        
        with open(private_key_path, "rb") as key_file:
            private_key = serialization.load_pem_private_key(
                key_file.read(),
                password=None,
            )
        
        # Decode base64 trước khi giải mã
        import base64
        encrypted_data = base64.b64decode(encrypted_data_b64.encode('utf-8'))

        decrypted_data = private_key.decrypt(
            encrypted_data,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        return decrypted_data.decode('utf-8')
    except (FileNotFoundError, ValueError, TypeError):
        # Nếu không tìm thấy key hoặc giải mã lỗi -> không có quyền
        return "--- BẠN KHÔNG CÓ QUYỀN XEM NỘI DUNG NÀY ---"
    except Exception as e:
        return f"--- LỖI GIẢI MÃ: {str(e)} ---"    
    
# --- LOGIC CHO MÃ HÓA LAI ---

def hybrid_encrypt(plain_text, public_key_pem):
    """
    Mã hóa dữ liệu sử dụng phương pháp lai.
    1. Tạo khóa đối xứng (session key) ngẫu nhiên.
    2. Dùng session key để mã hóa dữ liệu (dùng Fernet).
    3. Dùng public key (RSA) để mã hóa session key.
    4. Trả về một chuỗi JSON chứa cả hai phần đã mã hóa.
    """
    if not plain_text:
        return None

    # 1. Tạo session key ngẫu nhiên
    session_key = Fernet.generate_key()
    f = Fernet(session_key)

    # 2. Mã hóa dữ liệu bằng session key
    encrypted_data = f.encrypt(plain_text.encode('utf-8'))

    # 3. Mã hóa session key bằng public key
    public_key = serialization.load_pem_public_key(public_key_pem.encode('utf-8'))
    encrypted_session_key = public_key.encrypt(
        session_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )

    # 4. Đóng gói kết quả thành JSON, sử dụng base64 để đảm bảo an toàn khi truyền tải
    import base64
    output = {
        'encrypted_key': base64.b64encode(encrypted_session_key).decode('utf-8'),
        'encrypted_data': base64.b64encode(encrypted_data).decode('utf-8')
    }
    return json.dumps(output)


def hybrid_decrypt(json_data, username):
    """
    Giải mã dữ liệu được mã hóa bằng phương pháp lai.
    1. Parse chuỗi JSON, lấy ra encrypted_key và encrypted_data.
    2. Dùng private key để giải mã encrypted_key -> lấy lại session key.
    3. Dùng session key để giải mã encrypted_data -> lấy lại dữ liệu gốc.
    """
    if not json_data:
        return ""
        
    try:
        # 1. Parse JSON
        data_to_decrypt = json.loads(json_data)
        import base64
        encrypted_session_key = base64.b64decode(data_to_decrypt['encrypted_key'])
        encrypted_data = base64.b64decode(data_to_decrypt['encrypted_data'])

        # Lấy private key từ file
        private_key_path = os.path.join(settings.BASE_DIR, 'private_keys', f'{username}_private_key.pem')
        with open(private_key_path, "rb") as key_file:
            private_key = serialization.load_pem_private_key(
                key_file.read(), password=None
            )

        # 2. Giải mã session key bằng private key
        session_key = private_key.decrypt(
            encrypted_session_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )

        # 3. Dùng session key để giải mã dữ liệu
        f = Fernet(session_key)
        decrypted_data = f.decrypt(encrypted_data)

        return decrypted_data.decode('utf-8')

    except FileNotFoundError:
        return "--- BẠN KHÔNG CÓ QUYỀN XEM (không tìm thấy khóa riêng tư) ---"
    except (json.JSONDecodeError, KeyError):
        return "--- DỮ LIỆU MÃ HÓA BỊ LỖI HOẶC KHÔNG HỢP LỆ ---"
    except Exception as e:
        return f"--- LỖI GIẢI MÃ KHÔNG XÁC ĐỊNH: {str(e)} ---"    