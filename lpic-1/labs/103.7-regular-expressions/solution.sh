# Lines that are empty, or have only spaces, before the end or a #.
grep -Ev '^[[:space:]]*(#|$)' ~/server.conf >~/active.conf

# -o prints the match instead of the line. The backslash makes the dot a dot.
grep -oE '([0-9]{1,3}\.){3}[0-9]{1,3}' ~/mixed.txt | sort -u >~/addresses.txt

grep -iE '^[aeiou].*ing$' ~/words.list >~/words.txt

# -F (or fgrep) takes the text as it is, so . and * have no special meaning.
echo "literal = $(grep -cF 'a.b*c' ~/mixed.txt)" >~/answers

# With another separator than / the URL needs no backslashes. /^listen/ limits the second command.
sed -i -e 's|http://|https://|g' -e '/^listen/s/8080/8443/' ~/server.conf
cat ~/server.conf
