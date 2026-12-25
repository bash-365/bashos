rm -rf "${S:?}/app"
mkdir -p "$S"/app/{releases/v1,releases/v2,backup,links,data/cache}
cd "$S/app"
ln -s releases/v1 current
echo 'my notes' >notes.txt
echo 'mode=exam' >config.ini
ln config.ini data/cache/7f3a.tmp
cp config.ini data/copy.ini
ln -s ../notes.txt links/notes
ln -s ../releases/v2 links/new
ln -s ../releases/v0 links/oldest
ln -s /no/such/place links/lost
chown -hR student: "$S/app"
blank_answers other_name
