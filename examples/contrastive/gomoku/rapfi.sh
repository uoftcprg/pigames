ENGINE_PATH=engines/gomoku/
ENGINE=rapfi
COUNT=3
DEPTHS="1 2 4 8"
DELTA=100
OPENINGS_PATH=lib/gomocup-results/gomocup2026results/*.txt
SEED=42
MATCHES_COUNT=60

mkdir -p examples/contrastive/data/gomoku/$ENGINE/$DELTA

for EXPERT_DEPTH in $DEPTHS; do
	for AMATEUR_DEPTH in $DEPTHS; do
		for OPPONENT_DEPTH in $DEPTHS; do
			./examples/contrastive/gomoku/rapfi.py ${ENGINE_PATH}pbrain-$ENGINE $COUNT $EXPERT_DEPTH $AMATEUR_DEPTH $OPPONENT_DEPTH $DELTA "$OPENINGS_PATH" $SEED $MATCHES_COUNT > examples/contrastive/data/gomoku/$ENGINE/$DELTA/$EXPERT_DEPTH-$AMATEUR_DEPTH-$OPPONENT_DEPTH.jsonl
		done
	done
done
