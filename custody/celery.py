import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'custody.settings')

app = Celery('custody')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
