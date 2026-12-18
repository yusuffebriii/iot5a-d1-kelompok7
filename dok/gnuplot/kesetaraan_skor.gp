# Skor kelas papan ESP32-S3 terhadap Python, 100 vektor x 12 kelas. Data: dat/kesetaraan_skor.dat
load "gnuplot/umum.gp"
set terminal pdfcairo enhanced font "Arial,10" size 11cm,10cm
set output "gbr/kesetaraan_skor.pdf"
set grid xtics ytics lc rgb "#dddddd"
set xlabel "Skor dari Python (titik mengambang)"
set ylabel "Skor dari papan (Rust, int8)"
set size ratio -1
set key top left
plot "dat/kesetaraan_skor.dat" using 1:2 with points pt 7 ps 0.35 lc rgb "#1f4e79" title "1200 pasangan skor", \
     x ls 9 title "garis y = x"
