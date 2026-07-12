"""
Creates baseline demo data for local development:
  - admin / admin123   (superuser)
  - tech  / tech123    (technician role)
  - a handful of asset categories

Safe to run multiple times (idempotent - uses get_or_create / exists() checks).
Called by setup_windows.bat and setup_linux.sh.
"""
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'custody.settings')
import django
django.setup()

from django.contrib.auth.models import User
from asset_management.models import AssetCategory

if not User.objects.filter(username='admin').exists():
    admin = User.objects.create_superuser('admin', 'admin@custody.app', 'admin123')
    admin.profile.role = 'ADMIN'
    admin.profile.save()
    print('Created admin user: admin/admin123')
else:
    print('admin user already exists, skipping')

if not User.objects.filter(username='tech').exists():
    tech = User.objects.create_user('tech', 'tech@custody.app', 'tech123')
    tech.profile.role = 'TECH'
    tech.profile.save()
    print('Created technician user: tech/tech123')
else:
    print('tech user already exists, skipping')

categories = ['Laptops', 'Cameras', 'Servers', 'Network Equipment', 'Storage Media']
for cat in categories:
    AssetCategory.objects.get_or_create(name=cat)
print('Asset categories ready:', ', '.join(categories))

print('Demo data setup complete.')
