rm -f "${S:?}"/{active.conf,addresses.txt,words.txt}
cat >"$S/server.conf" <<'END'
# The front door
listen 8080

  # indented comment
root /srv/www
upstream http://10.0.0.8:8080/ http://10.0.0.9:8080/

name shop#1
END
cat >"$S/mixed.txt" <<'END'
login from 10.0.0.23 port 5050
login from 192.168.7.9 port 22, then 10.0.0.23 again
version 2.11 of a.b*c
pattern a.b*c and axbbc
address 172.16.254.1.
nothing here, not even aXbbbc
END
printf '%s\n' interesting string Evening opening upping sing 'ending up' Ingrid Outing running >"$S/words.list"
chown student: "$S"/{server.conf,mixed.txt,words.list}
blank_answers literal
