rm -rf "${S:?}/logs" "${S:?}/pieces"
rm -f "${S:?}"/{top3,part,departments,shout}.txt "${S:?}/SHA256SUMS"
mkdir "$S/logs"
make_log() { # make_log <seed> <lines>
  awk -v seed="$1" -v lines="$2" 'BEGIN {
    srand(seed)
    split("200 200 200 200 304 404 500", status, " ")
    for (i = 1; i <= lines; i++) {
      host = int(rand() * rand() * 40) + 10
      printf "192.0.2.%d - - [%02d/Mar/2026:%02d:%02d:%02d +0000] \"GET /page/%d HTTP/1.1\" %s %d\n",
        host, i / lines * 27 + 1, rand() * 24, rand() * 60, rand() * 60, rand() * 90, status[int(rand() * 7) + 1], rand() * 9000 + 200
    }
  }'
}
make_log 11 940 >"$S/logs/access.log"
make_log 23 700 | xz >"$S/logs/old.log.xz"
cat >"$S/people.csv" <<'END'
name,department,city
Ana,Sales,Porto
Bo,Support,Malmö
Chen,Engineering,Taipei
Dara,Sales,Dublin
Eli,Engineering,Haifa
Fay,Finance,Leeds
Gus,Support,Austin
END
chown -R student: "$S/logs" "$S/people.csv"
blank_answers old_errors
