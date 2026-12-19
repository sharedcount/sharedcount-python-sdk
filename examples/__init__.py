"""Run all seven operations with a configured SharedCountApi client."""


def run(client):
    urls = [
        'https://example.org/article?topic=a+b&lang=en#comments',
        'https://example.org/café',
    ]
    counts = client.get(urls[0])
    submission = client.bulkPost(urls)
    # API errors can also be JSON. Poll once only if a job was created.
    batch = None
    if isinstance(submission, dict) and isinstance(submission.get('bulk_id'), str):
        batch = client.bulkGet(submission['bulk_id'])
    return {
        'counts': counts,
        'submission': submission,
        'batch': batch,
        'usage': client.usage(),
        'quota': client.quota(),
        'domains': client.getDomainWhiteList(),
        'status': client.status(),
    }
