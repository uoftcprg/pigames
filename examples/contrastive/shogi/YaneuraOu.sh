ENGINE_PATH=engines/shogi/
ENGINE=YaneuraOu
MULTI_PV=3
DEPTHS="1 2 4 8"
DELTA=100
OPENINGS_PATH=engines/shogi/start_sfens_ply24.txt
SEED=42
MATCHES_COUNT=100

mkdir -p examples/contrastive/data/shogi/$ENGINE/$DELTA

for EXPERT_DEPTH in $DEPTHS; do
	for AMATEUR_DEPTH in $DEPTHS; do
		for OPPONENT_DEPTH in $DEPTHS; do
			./examples/contrastive/shogi/YaneuraOu.py $ENGINE_PATH$ENGINE $MULTI_PV $EXPERT_DEPTH $AMATEUR_DEPTH $OPPONENT_DEPTH $DELTA $OPENINGS_PATH $SEED $MATCHES_COUNT > examples/contrastive/data/shogi/$ENGINE/$DELTA/$EXPERT_DEPTH-$AMATEUR_DEPTH-$OPPONENT_DEPTH.jsonl
		done
	done
done
