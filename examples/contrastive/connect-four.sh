OPENINGS_COUNT=4
SEED=42
MATCHES_COUNT=300
HORIZONS="2 4 6 8 10 12"

declare -A OPPONENTS=(
	["centre-2"]="centre 2"
	["centre-4"]="centre 4"
	["centre-6"]="centre 6"
	["centre-8"]="centre 8"
	["centre-10"]="centre 10"
	["centre-12"]="centre 12"
	["random-2"]="random 2"
	["random-4"]="random 4"
	["random-6"]="random 6"
	["random-8"]="random 8"
	["random-10"]="random 10"
	["random-12"]="random 12"
	["softmax-1"]="softmax 1"
	["softmax-2"]="softmax 2"
	["softmax-4"]="softmax 4"
)

for OPPONENT in ${!OPPONENTS[@]}; do
	mkdir -p examples/contrastive/data/connect-four/$OPPONENT

	for RULE in first random distance safe; do
		./examples/contrastive/connect-four.py $RULE 0 ${OPPONENTS[$OPPONENT]} $OPENINGS_COUNT $SEED $MATCHES_COUNT > examples/contrastive/data/connect-four/$OPPONENT/$RULE-0.jsonl
	done

	for RULE in value sum reply; do
		for HORIZON in $HORIZONS; do
			./examples/contrastive/connect-four.py $RULE $HORIZON ${OPPONENTS[$OPPONENT]} $OPENINGS_COUNT $SEED $MATCHES_COUNT > examples/contrastive/data/connect-four/$OPPONENT/$RULE-$HORIZON.jsonl
		done
	done
done
