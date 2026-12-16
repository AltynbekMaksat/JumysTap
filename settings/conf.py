from decouple import config

SECRET_KEY = config('DJANGO_SECRET_KEY')
REDIS_URL = config('REDIS_URL', default='redis://127.0.0.1:6379/1')
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default='redis://127.0.0.1:6379/0')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default=CELERY_BROKER_URL)
