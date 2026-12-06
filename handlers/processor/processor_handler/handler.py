from aws_lambda_powertools import Logger, Metrics, Tracer
from aws_lambda_powertools.metrics import MetricUnit
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.parser.models import (
    S3EventNotificationEventBridgeModel,
    SqsRecordModel,
)
from aws_lambda_powertools.utilities.parser.types import Json
from aws_lambda_powertools.utilities.typing import LambdaContext

from common.keys import image_id_from_upload_key

from .image import InvalidImageError
from .processor import process_image


class S3NotificationSqsRecord(SqsRecordModel):  # type: ignore[override]
    body: Json[
        S3EventNotificationEventBridgeModel
    ]  # deserialize S3 put event data from JSON string


processor = BatchProcessor(
    event_type=EventType.SQS,
    model=S3NotificationSqsRecord,
    raise_on_entire_batch_failure=False,
)
tracer = Tracer()
logger = Logger()
metrics = Metrics()


@tracer.capture_method
def record_handler(record: S3NotificationSqsRecord):
    key = record.body.detail.object.key
    try:
        image_id = image_id_from_upload_key(key)
    except ValueError:
        logger.warning("Ignoring object with unexpected key", extra={"key": key})
        metrics.add_metric(name="IgnoredUploadKeys", unit=MetricUnit.Count, value=1)
        return

    try:
        process_image(record.body.detail.bucket.name, image_id)
    except InvalidImageError:
        return
    except Exception:
        logger.exception("Failed to process image", extra={"image_id": image_id})
        raise


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics
def handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
