log=$S/logs/access.log
same() { diff <(sed 's/^[[:space:]]*//; s/[[:space:]]\+/ /g' "$1") -; }
ok 'the three busiest addresses' "awk '{ n[\$1]++ } END { for (a in n) print n[a], a }' $log | sort -rn | head -n 3 | same $S/top3.txt"
ok 'lines 101 to 110' "awk 'NR >= 101 && NR <= 110' $log | diff $S/part.txt -"
ok 'the departments' "printf 'Engineering\nFinance\nSales\nSupport\n' | diff $S/departments.txt -"
ok 'the text in capitals' 'grep -x "ANA,SALES,PORTO" "$S/shout.txt" && grep "^BO,SUPPORT,MALM" "$S/shout.txt" && ! grep "[a-z]" "$S/shout.txt"'
ok 'old_errors is right' "[ \"\$(answer old_errors)\" = \"\$(xzcat $S/logs/old.log.xz | awk '\$(NF-1) == 404' | wc -l)\" ]"
ok 'the old log is still compressed' '[ -e "$S/logs/old.log.xz" ] && [ ! -e "$S/logs/old.log" ]'
ok 'the pieces have 100 lines and add up' '[ "$(wc -l <"$S/pieces/part-aa")" = 100 ] && cat "$S"/pieces/part-* | cmp - "$S/logs/access.log"'
ok 'the checksum is right' 'cd "$S" && grep access.log SHA256SUMS && sha256sum -c SHA256SUMS'
finish
