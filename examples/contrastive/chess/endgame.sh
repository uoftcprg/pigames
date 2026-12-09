ENGINE_PATH=engines/chess/
ENGINE=stockfish
TABLEBASE_PATH=engines/chess/syzygy
EXPERT_DEPTH=8
DEPTHS="1 2 4 6 8 10"
POSITIONS_COUNT=80
SEED=42
MATCHES_COUNT=600

mkdir -p examples/contrastive/data/chess/endgame

./examples/contrastive/chess/positions.py $POSITIONS_COUNT $SEED > examples/contrastive/data/chess/endgame/positions.txt

for OPPONENT_DEPTH in $DEPTHS; do
	mkdir -p examples/contrastive/data/chess/endgame/$OPPONENT_DEPTH

	for RULE in search random; do
		./examples/contrastive/chess/endgame.py $ENGINE_PATH$ENGINE $TABLEBASE_PATH $RULE $EXPERT_DEPTH 0 $OPPONENT_DEPTH examples/contrastive/data/chess/endgame/positions.txt $SEED $MATCHES_COUNT > examples/contrastive/data/chess/endgame/$OPPONENT_DEPTH/$RULE-0.jsonl
	done

	for RULE in value sum reply; do
		for AMATEUR_DEPTH in $DEPTHS; do
			./examples/contrastive/chess/endgame.py $ENGINE_PATH$ENGINE $TABLEBASE_PATH $RULE $EXPERT_DEPTH $AMATEUR_DEPTH $OPPONENT_DEPTH examples/contrastive/data/chess/endgame/positions.txt $SEED $MATCHES_COUNT > examples/contrastive/data/chess/endgame/$OPPONENT_DEPTH/$RULE-$AMATEUR_DEPTH.jsonl
		done
	done
done
