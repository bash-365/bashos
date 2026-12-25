ok '~/active.conf has the four active lines' \
  '[ "$(sed "s/https:/http:/g; s/^listen 8443/listen 8080/" "$S/active.conf")" = "$(printf "%s\n" "listen 8080" "root /srv/www" "upstream http://10.0.0.8:8080/ http://10.0.0.9:8080/" "name shop#1")" ]'
ok '~/addresses.txt has the three addresses' \
  'diff "$S/addresses.txt" <(sort -u "$S/addresses.txt") && [ "$(LC_ALL=C sort "$S/addresses.txt")" = "$(printf "10.0.0.23\n172.16.254.1\n192.168.7.9")" ]'
ok '~/words.txt has the five words' '[ "$(LC_ALL=C sort "$S/words.txt")" = "$(printf "%s\n" Evening Outing interesting opening upping)" ]'
ok 'literal is right' '[ "$(answer literal)" = 2 ]'
ok 'every URL in ~/server.conf uses https' '! grep "http://" "$S/server.conf" && [ "$(grep -o "https://" "$S/server.conf" | wc -l)" = 2 ]'
ok 'the listen line has port 8443, the URLs do not' 'grep -x "listen 8443" "$S/server.conf" && [ "$(grep -o ":8080" "$S/server.conf" | wc -l)" = 2 ]'
finish
