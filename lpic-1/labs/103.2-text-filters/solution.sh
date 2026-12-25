# uniq only joins equal lines that follow each other, so sort comes first.
cut -d ' ' -f 1 ~/logs/access.log | sort | uniq -c | sort -rn | head -n 3 | tee ~/top3.txt

# With head and tail: head -n 110 ~/logs/access.log | tail -n 10
sed -n '101,110p' ~/logs/access.log >~/part.txt

tail -n +2 ~/people.csv | cut -d , -f 2 | sort -u >~/departments.txt

tr '[:lower:]' '[:upper:]' <~/people.csv >~/shout.txt

# The status is followed by the size at the end of the line. A plain 404 could also match a page or a size.
echo "old_errors = $(xzcat ~/logs/old.log.xz | grep -cE ' 404 [0-9]+$')" >~/answers

mkdir ~/pieces
split -l 100 ~/logs/access.log ~/pieces/part-

sha256sum ~/logs/access.log >~/SHA256SUMS
