rm -f "${S:?}"/{out,err,both}.txt
rm -rf "${S:?}/made"
cat >/usr/local/bin/report <<'END'
#!/bin/sh
echo 'line 1: starting'
echo 'line 2: warning, disk almost full' >&2
echo 'line 3: finished'
END
chmod 755 /usr/local/bin/report
echo 'kept from last week' >"$S/history.txt"
printf 'plan.txt\nmy notes.txt\nJune report.odt\nREADME\n' >"$S/names.txt"
chown student: "$S/history.txt" "$S/names.txt"
