#!/usr/bin/env python3

from sys import stdin

from jsonlines import Reader


def main():
    reader = Reader(stdin)
    scores = [data['result'][0] for data in reader]

    print(sum(scores) / len(scores))


if __name__ == '__main__':
    main()
