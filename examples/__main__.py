"""Run the example against the checkout's loopback HTTP stub."""

from sharedcount import SharedCountApi
from tests.stub import stub_server

from . import run


def main():
    with stub_server() as server, SharedCountApi('example') as client:
        client.url = server.base_url
        for name, result in run(client).items():
            print(name, result)


if __name__ == '__main__':
    main()
