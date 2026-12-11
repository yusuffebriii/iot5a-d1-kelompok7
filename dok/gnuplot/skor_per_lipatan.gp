# Macro-F1 per lipatan (batch uji) untuk tiga model. Data: dat/skor_per_lipatan.dat
load "gnuplot/umum.gp"
set output "gbr/skor_per_lipatan.pdf"
set style data histograms
set style histogram clustered gap 1
set style fill solid 0.85 border -1
set boxwidth 0.9
set yrange [0:1.05]
set ylabel "Macro-F1"
set xlabel "Batch uji (lipatan)"
set xtics noenhanced
plot "dat/skor_per_lipatan.dat" using 3:xtic(2) lc rgb "#7f7f7f" title "Tebak mayoritas", \
     ""                         using 4         lc rgb "#1f4e79" title "Regresi logistik", \
     ""                         using 5         lc rgb "#c55a11" title "MLP kecil"
