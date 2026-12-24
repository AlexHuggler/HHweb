# The figures

The pictures on the home page are drawn by code, in Blender. To change one, edit `holder.py`, draw it again, and rebuild the web sizes.

    pip install bpy pillow numpy opencv-python-headless
    mkdir out
    python holder.py hero  out/hold.png  1300 26 0
    python holder.py hero  out/hug.png   1300 26 1
    python holder.py film  out/film.png  1000 24
    python holder.py field out/field.png 1000 24
    python holder.py open  out/open.png  1200 24
    i=1; for t in .16 .42 .70 .93 1.10 1.04; do python holder.py hero out/frame-$i.png 860 14 $t; i=$((i+1)); done
    python images.py out

The phones show the apps' real screens: `../tech-teleprompter/recording.webp` and `fieldpad-screen.webp`.
