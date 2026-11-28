from processor_handler.handler import handler

from .builders import make_s3_put_event, make_sqs_event


def test_only_malformed_message_is_reported_as_failure(lambda_context):
    event = make_sqs_event(make_s3_put_event(), "nope")
    assert handler(event, lambda_context) == {
        "batchItemFailures": [{"itemIdentifier": "m2"}]
    }


def test_all_messages_are_successful(lambda_context):
    event = make_sqs_event(make_s3_put_event(), make_s3_put_event())
    result = handler(event, lambda_context)
    assert result == {"batchItemFailures": []}


def test_every_failed_message_is_reported_when_whole_batch_fails(lambda_context):
    event = make_sqs_event("{}", "nope")
    result = handler(event, lambda_context)
    assert result == {
        "batchItemFailures": [{"itemIdentifier": "m1"}, {"itemIdentifier": "m2"}]
    }
