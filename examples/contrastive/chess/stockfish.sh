ENGINE_PATH=engines/chess/
ENGINE=stockfish
MULTI_PV=3
DEPTHS="1 2 4 6 8 10"
DELTA=10
OPENINGS_PATH=lib/books/8moves_v3.pgn.zip
SEED=42
MATCHES_COUNT=100

mkdir -p examples/contrastive/data/chess/$ENGINE/$DELTA

for EXPERT_DEPTH in $DEPTHS; do
	for AMATEUR_DEPTH in $DEPTHS; do
		for OPPONENT_DEPTH in $DEPTHS; do
			./examples/contrastive/chess/chess_.py $ENGINE_PATH$ENGINE $MULTI_PV $EXPERT_DEPTH $AMATEUR_DEPTH $OPPONENT_DEPTH $DELTA $OPENINGS_PATH $SEED $MATCHES_COUNT > examples/contrastive/data/chess/$ENGINE/$DELTA/$EXPERT_DEPTH-$AMATEUR_DEPTH-$OPPONENT_DEPTH.jsonl
		done
	done
done
