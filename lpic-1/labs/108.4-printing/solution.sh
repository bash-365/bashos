# -E at the end enables the queue and makes it accept jobs.
sudo lpadmin -p office -v socket://printer.lpic1.test:9100 -E
sudo lpadmin -d office

# lpq shows the number and the file of each job. lprm and cancel take the number.
lpq -P reception
lprm -P reception "$(lpq -P reception | awk '/draft.txt/ { print $3 }')"

# Two separate switches: enabled means that it prints, accepting that it takes new jobs.
sudo cupsenable reception
sudo cupsaccept reception
lpstat -t

echo 'cups_port = 631' >~/answers
