# Pesan per jam di platform 5C. Data: ../hasil/gabungan/penerimaan_per_jam.csv
load "gnuplot/umum.gp"
set output "gbr/penerimaan_per_jam.pdf"
set datafile separator ","
set style data histograms
set style histogram rowstacked
set style fill solid 0.85 noborder
set boxwidth 0.7
set xtics rotate by -45 nomirror
set xlabel "Tanggal dan jam (UTC), Desember 2026"
set ylabel "Pesan per jam"
set yrange [0:7000]
set key top right
plot "../hasil/gabungan/penerimaan_per_jam.csv" skip 2 using 3:xtic(1) lc rgb "#1f4e79" title "Diterima", \
     "" skip 2 using 5 lc rgb "#c55a11" fs pattern 2 title "Duplikat dibuang"
