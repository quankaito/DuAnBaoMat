# core/management/commands/generate_keys.py
import os
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from core.models import NhanVien

class Command(BaseCommand):
    help = 'Generates RSA public/private key pair for a specific user.'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='The username of the NhanVien to generate keys for.')

    def handle(self, *args, **kwargs):
        username = kwargs['username']
        try:
            user = NhanVien.objects.get(username=username)
        except NhanVien.DoesNotExist:
            raise CommandError(f'User "{username}" does not exist.')

        # Sinh cặp khóa RSA 2048-bit
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        # Lấy private key dưới định dạng PEM
        pem_private_key = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )

        # Lấy public key dưới định dạng PEM
        public_key = private_key.public_key()
        pem_public_key = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        # Lưu public key vào CSDL
        user.public_key = pem_public_key.decode('utf-8')
        user.save()

        # Lưu private key vào file
        keys_dir = os.path.join(settings.BASE_DIR, 'private_keys')
        os.makedirs(keys_dir, exist_ok=True)
        private_key_path = os.path.join(keys_dir, f'{user.username}_private_key.pem')
        with open(private_key_path, 'wb') as f:
            f.write(pem_private_key)

        self.stdout.write(self.style.SUCCESS(f'Successfully generated and saved keys for user "{username}".'))