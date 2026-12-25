"""Run all seven operations with a configured SharedCountApi client."""


def run(client):
    urls = [
        'https://example.org/article?topic=a+b&lang=en#comments',
        'https://example.org/café',
    ]
    counts = client.get(urls[0])
    submission = client.bulkPost(urls)
    # If all URLs are invalid, the API returns an empty bulk_id.
    bulk_id = submission.get('bulk_id') if isinstance(submission, dict) else None
    batch = None
    if isinstance(bulk_id, str) and bulk_id:
        batch = client.bulkGet(bulk_id)
    return {
        'counts': counts,
        'submission': submission,
        'batch': batch,
        'usage': client.usage(),
        'quota': client.quota(),
        'domains': client.getDomainWhiteList(),
        'status': client.status(),
    }
