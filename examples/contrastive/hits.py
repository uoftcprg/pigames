#!/usr/bin/env python3

from collections import defaultdict
from sys import stdin

from jsonlines import Reader


def main():
    ranks = defaultdict(list)

    for data in Reader(stdin):
        actions = data['actions']
        move = data['move']

        ranks[data['glyph']].append(
            actions.index(move) + 1 if move in actions else 0,
        )

    print('glyph', 'count', 'hit@1', 'hit@3', 'MRR', sep='\t')

    for glyph, rs in sorted(ranks.items()):
        print(
            glyph or '-',
            len(rs),
            f'{sum(r == 1 for r in rs) / len(rs):.3f}',
            f'{sum(1 <= r <= 3 for r in rs) / len(rs):.3f}',
            f'{sum(1 / r for r in rs if r) / len(rs):.3f}',
            sep='\t',
        )


if __name__ == '__main__':
    main()
