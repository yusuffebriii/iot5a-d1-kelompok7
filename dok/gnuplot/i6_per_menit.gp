# Pesan inferensi per menit selama uji I6. Data: ../hasil/i6/i6_per_menit.csv
load "gnuplot/umum.gp"
set output "gbr/i6_per_menit.pdf"
set datafile separator ","
set xdata time
set timefmt "%H:%M:%S"
set format x "%H:%M"
set xlabel "Jam (WIB), 19-12-2026"
set ylabel "Pesan per menit"
set yrange [0:85]
set style fill solid 0.85 noborder
set boxwidth 22
set key top right horizontal
plot "../hasil/i6/i6_per_menit.csv" skip 1 using (timecolumn(1)-12):5 with boxes lc rgb "#1f4e79" title "Dikonfirmasi broker (PUBACK)", \
     "" skip 1 using (timecolumn(1)+12):6 with boxes lc rgb "#c55a11" title "Gagal (dibuang)"
