# Lama gangguan dan waktu pulih uji I6 -- Data simulasi atas izin dosen. Data: dat/i6_simulasi.dat
load "gnuplot/umum.gp"
set output "gbr/i6_simulasi.pdf"
set style data histograms
set style histogram clustered gap 1
set style fill solid 0.85 border -1
set ylabel "Detik"
set xtics noenhanced
set yrange [0:*]
set key top right
set label 1 "SIMULASI" at graph 0.02, graph 0.93 tc rgb "#a50021" font "Arial,12"
plot "dat/i6_simulasi.dat" using 2:xtic(1) lc rgb "#7f7f7f" title "Lama gangguan", \
     "" using 3 lc rgb "#1f4e79" title "Waktu pulih setelah gangguan berakhir"
