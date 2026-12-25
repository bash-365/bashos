cancel -a 2>/dev/null || true
for queue in office reception; do lpadmin -x "$queue" 2>/dev/null || true; done
rm -f /etc/cups/lpoptions "${S:?}/.cups/lpoptions"
lpadmin -p reception -v socket://reception.lpic1.test:9100 2>/dev/null
cupsaccept reception
cupsdisable -r 'out of paper' reception
for file in invoice.txt draft.txt letter.txt; do
  echo "$file" >"/tmp/$file"
  chmod 644 "/tmp/$file"
  (cd /tmp && runuser -u student -- lpr -P reception "$file")
done
cupsreject -r 'out of paper' reception
blank_answers cups_port
