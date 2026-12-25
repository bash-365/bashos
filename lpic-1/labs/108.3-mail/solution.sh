echo 'webmaster: student' | sudo tee -a /etc/aliases
# The mail server reads a compiled copy of the file, which newaliases updates.
sudo newaliases

echo student | sudo -u leo tee /home/leo/.forward

# mailq is the same as sendmail -bp and postqueue -p.
mailq
echo "stuck_recipient = $(mailq | grep -o 'support@.*')" >~/answers

id=$(mailq | awk '/^[0-9A-F]/ { print $1; exit }' | tr -d '*!')
sudo postsuper -d "$id"
mailq
