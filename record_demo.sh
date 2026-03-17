#!/bin/bash
# TenderFish Demo Recording Script
# Records the browser window while automating the demo flow

set -e
export DISPLAY=:0

OUTDIR="/home/mattrock/Projects/TenderFish/demo"
mkdir -p "$OUTDIR"
VIDEO_OUT="$OUTDIR/tenderfish_demo.mp4"

# Window dimensions for recording (16:9 ratio)
WIN_W=1280
WIN_H=720

echo "[1/6] Opening Firefox..."
# Kill any existing Firefox to start clean
pkill -f firefox 2>/dev/null; sleep 2

# Launch Firefox at specific size, positioned at top-left
firefox --new-window --width=$WIN_W --height=$WIN_H "http://localhost:3001" &
FIREFOX_PID=$!
sleep 5

# Find the Firefox window and resize/position it
WIN_ID=$(xdotool search --name "TenderFish" | head -1)
if [ -z "$WIN_ID" ]; then
    WIN_ID=$(xdotool search --pid $FIREFOX_PID | head -1)
fi
if [ -z "$WIN_ID" ]; then
    echo "Could not find Firefox window, using active window"
    WIN_ID=$(xdotool getactivewindow)
fi

echo "Window ID: $WIN_ID"
xdotool windowactivate "$WIN_ID"
xdotool windowmove "$WIN_ID" 0 0
xdotool windowsize "$WIN_ID" $WIN_W $WIN_H
sleep 2

# Get actual window geometry for recording
eval $(xdotool getwindowgeometry --shell "$WIN_ID")
echo "Recording area: ${WIDTH}x${HEIGHT} at +${X}+${Y}"

echo "[2/6] Starting recording..."
# Record with ffmpeg - capture just the window area
ffmpeg -y \
    -f x11grab \
    -framerate 30 \
    -video_size "${WIDTH}x${HEIGHT}" \
    -i ":0+${X},${Y}" \
    -c:v libx264 \
    -preset fast \
    -crf 20 \
    -pix_fmt yuv420p \
    "$VIDEO_OUT" &
FFMPEG_PID=$!
sleep 2

echo "[3/6] Demo flow starting..."

# Wait for page to fully render
sleep 3

# Scroll down slowly to show the form
echo "  Scrolling through form..."
for i in $(seq 1 8); do
    xdotool key --window "$WIN_ID" Down
    sleep 0.5
done
sleep 2

# Scroll back to top
xdotool key --window "$WIN_ID" Home
sleep 1

# Scroll down to the submit button area
echo "  Scrolling to submit button..."
for i in $(seq 1 12); do
    xdotool key --window "$WIN_ID" Down
    sleep 0.3
done
sleep 1

# Click the submit button (should be visible near bottom)
# Find and click "Search" button - it's near bottom center of the form
echo "  Clicking Search button..."
BUTTON_X=$((X + WIDTH / 2))
BUTTON_Y=$((Y + HEIGHT - 80))
xdotool mousemove $BUTTON_X $BUTTON_Y
sleep 0.5
xdotool click 1
sleep 3

echo "[4/6] Waiting for agents to complete (this takes 3-5 min)..."
# Poll the API to know when to proceed
RUN_ID=""
for i in $(seq 1 10); do
    sleep 2
    # Try to extract run ID from the URL
    CURRENT_URL=$(xdotool getactivewindow getwindowname 2>/dev/null || echo "")
    if echo "$CURRENT_URL" | grep -q "run/"; then
        echo "  Navigated to run page"
        break
    fi
done

# Wait for the search to complete by polling the API
echo "  Polling for completion..."
for i in $(seq 1 80); do
    sleep 5
    # Check if any runs exist and their status
    RUNS=$(curl -s http://localhost:8000/api/sources 2>/dev/null)
    # Check the page content by looking for completion indicators
    # Just wait based on time - the UI will auto-update
    ELAPSED=$((i * 5))
    echo "  [$ELAPSED s] waiting..."

    # After ~4 minutes, assume we can proceed
    if [ $ELAPSED -ge 300 ]; then
        echo "  5 min elapsed, proceeding..."
        break
    fi
done

# Give extra time for UI to fully render results
sleep 10

echo "[5/6] Scrolling through results..."
# Scroll through the results page
for i in $(seq 1 6); do
    xdotool key --window "$WIN_ID" Down
    sleep 1
done
sleep 2

# Scroll more to see opportunities
for i in $(seq 1 8); do
    xdotool key --window "$WIN_ID" Down
    sleep 0.8
done
sleep 3

# Click on the first opportunity (should be a card near top)
echo "  Clicking first opportunity..."
xdotool key --window "$WIN_ID" Home
sleep 1
# Scroll down a bit to reach the first result card
for i in $(seq 1 10); do
    xdotool key --window "$WIN_ID" Down
    sleep 0.3
done
sleep 1

# Click in the middle of the page where results should be
OPP_X=$((X + WIDTH / 2))
OPP_Y=$((Y + HEIGHT / 2 + 50))
xdotool mousemove $OPP_X $OPP_Y
sleep 0.5
xdotool click 1
sleep 3

# Scroll through opportunity detail
echo "  Scrolling through detail..."
for i in $(seq 1 10); do
    xdotool key --window "$WIN_ID" Down
    sleep 0.8
done
sleep 3

echo "[6/6] Stopping recording..."
kill $FFMPEG_PID 2>/dev/null
wait $FFMPEG_PID 2>/dev/null

echo ""
echo "=== Recording complete ==="
echo "Video saved to: $VIDEO_OUT"
echo "Duration: ~$((SECONDS)) seconds"
echo ""
echo "To add voiceover later:"
echo "  ffmpeg -i $VIDEO_OUT -i voiceover.mp3 -c:v copy -c:a aac -shortest $OUTDIR/tenderfish_final.mp4"
