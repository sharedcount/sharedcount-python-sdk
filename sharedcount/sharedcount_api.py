import requests


class SharedCountApi:
    DOMAIN = 'sharedcount.com'

    def __init__(self, apiToken, subDomain='api', timeout=30):
        self.apiToken = apiToken
        self.url = 'https://' + subDomain + '.' + SharedCountApi.DOMAIN + '/v1.0'
        self.timeout = timeout
        self._session = requests.Session()

    def close(self):
        self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def getApiToken(self):
        return self._apiToken

    def setApiToken(self, value):
        if not isinstance(value, str):
            raise ValueError('Api token must be a string')
        self._apiToken = value

    def getUrl(self):
        return self._url

    def setUrl(self, value):
        self._url = value

    apiToken = property(getApiToken, setApiToken)
    url = property(getUrl, setUrl)

    def _request(self, method, path, *, authenticated=True, data=None, **params):
        if authenticated:
            params['apikey'] = self.apiToken

        # Requests exceptions can include the complete URL, including the API key.
        operation = f'SharedCount {method} /v1.0{path}'
        try:
            response = self._session.request(
                method, self.url + path, params=params, data=data, timeout=self.timeout
            )
        except requests.Timeout:
            raise requests.Timeout(f'{operation} timed out') from None
        except requests.ConnectionError:
            raise requests.ConnectionError(f'{operation} connection failed') from None
        except requests.RequestException as error:
            raise requests.RequestException(
                f'{operation} failed ({type(error).__name__})'
            ) from None

        # The API also returns useful JSON on non-2xx responses.
        try:
            return response.json()
        except ValueError:
            raise ValueError(
                f'{operation} returned invalid JSON (HTTP {response.status_code})'
            ) from None

    def get(self, urlToCheck):
        if not isinstance(urlToCheck, str):
            raise ValueError('Url must be a string')
        return self._request('GET', '', url=urlToCheck)

    def quota(self):
        return self._request('GET', '/quota')

    def usage(self):
        return self._request('GET', '/usage')

    def getDomainWhiteList(self):
        return self._request('GET', '/domain_whitelist')

    def status(self):
        return self._request('GET', '/status', authenticated=False)

    def bulkPost(self, urlsToCheck):
        if not isinstance(urlsToCheck, list):
            raise ValueError('Array must be provided')
        body = '\n'.join(str(elem) for elem in urlsToCheck).encode('utf-8')
        return self._request('POST', '/bulk', data=body)

    def bulkGet(self, bulkId):
        if not isinstance(bulkId, str):
            raise ValueError('Bulk id must be a string')
        return self._request('GET', '/bulk', bulk_id=bulkId)
