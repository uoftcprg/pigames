ENGINE_PATH=engines/shogi/
ENGINE=YaneuraOu
MULTI_PV=3
MOVETIME=1000
DELTA=10
GAMMA=1/4
OPENINGS_PATH=engines/shogi/start_sfens_ply24.txt
SEED=42
MATCHES_COUNT=50

./examples/watermark/shogi/YaneuraOu.py $ENGINE_PATH$ENGINE $MULTI_PV $MOVETIME $DELTA $GAMMA $OPENINGS_PATH $SEED $MATCHES_COUNT > examples/watermark/data/shogi/$ENGINE.jsonl
