"""Celery 异步任务 - 缩略图生成"""
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "creatvault",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
    task_soft_time_limit=240,
)


@celery_app.task(name="generate_thumbnail")
def generate_thumbnail(file_path: str, output_dir: str, sizes: list[tuple[int, int]] = None):
    """异步生成缩略图"""
    from PIL import Image
    import os

    if sizes is None:
        sizes = [(256, 256), (512, 512)]

    try:
        img = Image.open(file_path)
        basename = os.path.splitext(os.path.basename(file_path))[0]

        thumbs = []
        for w, h in sizes:
            thumb = img.copy()
            thumb.thumbnail((w, h), Image.LANCZOS)
            thumb_path = os.path.join(output_dir, f"{basename}_{w}x{h}.webp")
            thumb.save(thumb_path, "WEBP", quality=80)
            thumbs.append(thumb_path)

        return {"status": "success", "thumbnails": thumbs}
    except Exception as e:
        return {"status": "error", "error": str(e)}
