import requests, gzip, time, os, uuid, urllib.parse, re
from datetime import datetime, timedelta, timezone

datapath = os.path.abspath(os.path.dirname(__file__))
guide_dest = os.path.join(os.path.dirname(datapath), 'guide.xml')
guidegz_dest = os.path.join(os.path.dirname(datapath), 'guide.xml.gz')
days_to_grab = 5
lang = 'de'
magentacontentIDs = ["148", "389", "601", "4724"]
tvdigitalIDs = [71, 37, 38, 39, 40, 44, 41, 42, 56, 58, 770, 277, 507, 769, 763, 12033, 12193, 783, 532, 46, 47, 51, 50, 49, 48, 52, 64, 504, 564, 656, 57, 43, 771, 485, 568, 597, 551, 194, 104, 146, 659, 276, 537, 4003, 4005, 12125, 100, 66, 175, 12045, 12043, 511, 70, 115, 761, 54, 55, 757, 759, 402, 59, 60, 610, 12042, 613, 614, 12195, 603, 12148, 12147, 633, 450, 12046, 767, 615, 12178, 12184, 782, 452, 625, 627, 138, 453, 626, 471, 472, 590, 12035, 4004, 552, 154, 531, 133, 1183, 468, 4002, 558, 492, 766, 765, 527, 528, 529, 451, 778, 756, 12188, 12189, 53, 151, 153, 208, 259, 262, 280, 587, 636, 672, 1192, 10142, 12052, 12170, 12190]

try: os.remove(guide_dest)
except OSError: pass

today = datetime.today()
now = datetime.now()


def esc(text):
	return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def get_epgLength(days_to_grab, form="%Y-%m-%dT%H:%M:00.000Z"):
	calc_today = datetime(today.year, today.month, today.day, hour=0, minute=0, second=1)
	calc_then = datetime(today.year, today.month, today.day, hour=23, minute=59, second=59)
	calc_then += timedelta(days=days_to_grab)
	return calc_today.strftime(form), calc_then.strftime(form)


epg = ['<?xml version="1.0" encoding="UTF-8" ?>\n<!DOCTYPE tv SYSTEM "xmltv.dtd">\n\n\n<tv generator-info-name="Takealug EPG Grabber Ver. {}" generator-info-url="https://github.com/DeBaschdi/service.takealug.epg-grabber">\n'.format(str(now))]


def add_channel(channel_id, name, icon):
	epg.append(f'	<channel id="{channel_id}">\n')
	epg.append(f'		<display-name lang="{lang}">{name}</display-name>\n')
	epg.append(f'		<icon src="{icon}" />\n')
	epg.append('	</channel>\n')


def add_programme(channel_id, title, start, end, description, country, picture, subtitle, genre, date, season, episode, agerating, director, producer, actor, plain_desc=False):
	if isinstance(channel_id, int): channel_id = str(channel_id)
	if channel_id: channel_id = esc(channel_id)
	if title: title = esc(title)
	if description: description = esc(description.strip().replace('  ', ' ').replace('<br/>', '\n').replace('<br />', '\n').replace('\n\n', '\n'))
	if country: country = esc(country)
	if subtitle: subtitle = esc(subtitle)
	if genre: genre = esc(genre)
	if director: director = esc(director)
	if producer: producer = esc(producer)
	if actor: actor = esc(actor)

	epg.append('\n')
	if not (start and end and title): return
	epg.append(f'	<programme start="{start} +0000" stop="{end} +0000" channel="{channel_id}">\n')
	epg.append(f'		<title lang="{lang}">{title}</title>\n')
	if subtitle: epg.append(f'		<sub-title lang="{lang}">{subtitle}</sub-title>\n')
	if description and plain_desc:
		epg.append(f'		<desc lang="{lang}">{description}</desc>\n')
	elif description:
		info = ' '.join(f"{'' if not country else f'({country})'} {'' if not date else date} {'' if not season else f'• S{season}'} {'' if not episode else f'E{episode}'} {'' if not agerating else f'• FSK {agerating}'}".split())
		epg.append(f'		<desc lang="{lang}">{info}\n{description}</desc>\n')
	if director or producer or actor:
		epg.append('		<credits>\n')
		if director:
			for person in director.split(','): epg.append(f'			<director>{person}</director>\n')
		if actor:
			for person in actor.split(','): epg.append(f'			<actor>{person}</actor>\n')
		if producer:
			for person in producer.split(','): epg.append(f'			<producer>{person}</producer>\n')
		epg.append('		</credits>\n')
	if date: epg.append(f'		<date>{date}</date>\n')
	if genre:
		for item in genre.split(','): epg.append(f'		<category lang="{lang}">{item}</category>\n')
	if picture: epg.append(f'		<icon src="{picture}"/>\n')
	if country: epg.append(f'		<country>{country}</country>\n')
	if season and episode: epg.append(f'		<episode-num system="onscreen">S{season} E{episode}</episode-num>\n')
	elif season: epg.append(f'		<episode-num system="onscreen">S{season}</episode-num>\n')
	elif episode: epg.append(f'		<episode-num system="onscreen">E{episode}</episode-num>\n')
	if agerating:
		epg.append('		<rating>\n')
		epg.append(f'			<value>{agerating}</value>\n')
		epg.append('		</rating>\n')
	epg.append('	</programme>\n')


epg.append('\n\n')
add_channel('PULS24', 'PULS24', 'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2f/PULS24logo.png/640px-PULS24logo.png')
epg.append('\n\n')

tvdigital_header = {'user-agent': 'PIT-TVdigital-Android/14', 'accept-encoding': 'gzip'}
tvdigital_channels = requests.get('https://mobile.tvdigital.de/appdata?appVersion=50&bundleId=de.funke.tvdigital', headers=tvdigital_header, timeout=15).json()["channels"]
for channel in tvdigital_channels:
	add_channel(str(channel['id']), esc(channel['name']), "https://sender.epglogos.de/240x200/" + channel['img'])

epg.append('\n\n')

mac = str(uuid.uuid4())
ter = str(uuid.uuid4())

magenta_authenticate_url = 'https://api.prod.sngtv.magentatv.de/EPG/JSON/Authenticate'
magenta_channellist_url = 'https://api.prod.sngtv.magentatv.de/EPG/JSON/AllChannel'
magenta_data_url = 'https://api.prod.sngtv.magentatv.de/EPG/JSON/PlayBillList?userContentFilter=241221015&sessionArea=1&SID=ottall&T=PC_firefox_75'
magenta_authenticate = '{"areaid":"1","cnonce":"c4b11948545fb3089720dd8b12c81f8e","mac":"' + mac + '","preSharedKeyID":"NGTV000001","subnetId":"4901","templatename":"NGTV","terminalid":"' + ter + '","terminaltype":"WEB-MTV","terminalvendor":"WebTV","timezone":"UTC","usergroup":"-1","userType":3,"utcEnable":1}'
magenta_get_chlist = {'properties': [{'name': 'logicalChannel', 'include': '/channellist/logicalChannel/contentId,/channellist/logicalChannel/name,/channellist/logicalChannel/pictures/picture/imageType,/channellist/logicalChannel/pictures/picture/href'}], 'metaDataVer': 'Channel/1.1', 'channelNamespace': '2', 'filterlist': [{'key': 'IsHide', 'value': '-1'}], 'returnSatChannel': '0'}
magenta_header = {
	'Host': 'api.prod.sngtv.magentatv.de',
	'origin': 'https://web.magentatv.de',
	'referer': 'https://web.magentatv.de/',
	'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36',
	'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
	'Accept-Language': 'de,en-US;q=0.7,en;q=0.3',
	'Accept-Encoding': 'gzip, deflate, br',
	'Connection': 'keep-alive',
	'Upgrade-Insecure-Requests': '1'
}


def magentaSession():
	x = 0
	while x < 120:
		session = requests.Session()
		t = session.post(magenta_authenticate_url, timeout=5, data=magenta_authenticate, headers=magenta_header)
		if t.json().get("retcode", "0") == "-2":
			time.sleep(0.1)
			x = x + 1
			continue
		else: break
	session.headers.update({'X_CSRFToken': session.cookies["CSRFSESSION"]})
	return session


try:
	magenta_channels = magentaSession().post(magenta_channellist_url, json=magenta_get_chlist, headers=magenta_header, timeout=15).json()
	for channel in magenta_channels.get("channellist", []):
		channel_id = esc(channel['contentId'])
		if channel_id not in magentacontentIDs: continue
		channel_icon = ''
		for image in channel.get('pictures', []):
			if image.get('imageType') == '15':
				channel_icon = image.get('href', '')
		add_channel(channel_id, esc(channel['name']), channel_icon)
except Exception as e:
	print(f"[WARN] MagentaTV Senderliste konnte nicht geladen werden: {e}")

epg.append('\n')

api_headers = {
	'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/110.0',
	'Content-type': 'application/json;charset=utf-8',
	'X-Api-Date-Format': 'iso',
	'X-Api-Camel-Case': 'true',
	'referer': 'https://streaming.simplitv.at/'
}
time_start, time_end = get_epgLength(days_to_grab)
epg_url = "https://api.app.simplitv.at/v1/EpgTile/FilterProgramTiles"
prg_url = "https://api.app.simplitv.at/v2/Tile/GetTiles"
epg_post = {"platformCodename": "www", "from": time_start, "to": time_end}

try:
	epg_resp = requests.post(epg_url, headers=api_headers, json=epg_post, timeout=15).json().get("programs", {})
	prg_post = {
		"platformCodename": "www",
		"requestedTiles": [{"id": a["id"]} for k, v in epg_resp.items() if k == "puls24" for a in v]
	}
	epg_data = requests.post(prg_url, headers=api_headers, json=prg_post, timeout=15).json().get("tiles", []) if prg_post["requestedTiles"] else []
	for program in epg_data:
		actor, director, producer, other = [], [], [], []
		for i in program.get("people", []) or []:
			if i.get("roleCodename") == "director": director.append(i.get("fullName", ""))
			elif i.get("roleName") == "Produzent": producer.append(i.get("fullName", ""))
			elif i.get("roleCodename") == "actor": actor.append(i.get("fullName", ""))
			else: other.append("%s : %s" % (i.get("roleName", ""), i.get("fullName", "")))
		description = (program.get("description") or "").replace("\n\n", "")
		if other: description += "\n" + ', '.join(other)
		try: picture = program["images"][0]["url"]
		except (KeyError, IndexError, TypeError): picture = ""
		categories = program.get('categories', [])
		countries = program.get('countries', [])
		add_programme(
			"PULS24",
			program.get("title"),
			program["start"].split('+')[0].replace("-", "").replace("T", "").replace(":", ""),
			program["stop"].split('+')[0].replace("-", "").replace("T", "").replace(":", ""),
			description,
			', '.join([i['name'] for i in countries]) if len(countries) > 0 else "",
			picture,
			program.get("subTitle", ""),
			categories[-1]['name'] if len(categories) > 0 else "",
			program.get("date", ""),
			program.get('seasonNumber', ""),
			program.get("episodeNumber", ""),
			program.get("ageRating", ""),
			', '.join(filter(None, director)),
			', '.join(filter(None, producer)),
			', '.join(filter(None, actor)),
			plain_desc=True
		)
except Exception as e:
	print(f"[WARN] SimpliTV EPG (PULS24) übersprungen: {e}")

epg.append('\n')

broadcast_files = {}
day_to_start = datetime(today.year, today.month, today.day, hour=0, minute=0, second=1)
try:
	for i in range(0, days_to_grab):
		day_to_grab = int(datetime.timestamp(day_to_start))
		day_to_start += timedelta(days=1)
		params = '{"date":%s,"channels":%s}' % (day_to_grab, tvdigitalIDs)
		for a in requests.get("https://mobile.tvdigital.de/programbystation?data=" + urllib.parse.quote(params) + "&tmpl=app&device=androidv14&displayDensity=200&sdkInt=35", timeout=15).json():
			broad = [b["id"] for b in a.get("broadcasts", [])]
			if not broad: continue
			b_params = '{"broadcasts":%s}' % broad
			for t in requests.get("https://mobile.tvdigital.de/broadcastdetails?data=" + urllib.parse.quote(b_params) + "&tmpl=app&device=androidv14&displayDensity=200&sdkInt=35", timeout=15).json():
				contentID = t.get("n")
				if contentID: broadcast_files.setdefault(contentID, []).append(t)
except Exception as e:
	print(f"[WARN] TVdigital EPG-Abruf unvollständig: {e}")

for contentID in tvdigitalIDs:
	for item in broadcast_files.get(contentID, []):
		try:
			description = ""
			if item.get('o'): description = item.get('o') + "\n"
			if item.get('H', ""): description += '\n'.join(item.get('H', ""))
			if not description: description = 'No Program Information available'
			director_list, actor_list = [], []
			ad = item.get('G')
			if ad:
				for key, value in dict(zip(ad[::2], ad[1::2])).items():
					if value == "Regie": director_list.append(key)
					else: actor_list.append(f"{key} als {value}")
			start = datetime.fromtimestamp(item.get('startTime', ""), tz=timezone.utc).strftime('%Y%m%d%H%M%S')
			end = datetime.fromtimestamp(item.get('z', ""), tz=timezone.utc).strftime('%Y%m%d%H%M%S')
			season = item.get('B', "")
			episode = item.get('C', "")
			if episode: episode = re.sub(r"\D+", '#', episode).split('#')[0]
			if season: season = re.sub(r"\D+", '#', season).split('#')[0]
			add_programme(
				contentID,
				item.get('title', ""),
				start,
				end,
				description,
				item.get('u', ""),
				item.get('w', ""),
				item.get('E', ""),
				item.get('t', ""),
				item.get('v', ""),
				season,
				episode,
				item.get('K', ""),
				','.join(director_list),
				"",
				','.join(actor_list)
			)
		except (KeyError, IndexError, TypeError, ValueError): pass

epg.append('\n')

starttime, endtime = get_epgLength(days_to_grab, form="%Y%m%d%H%M%S")
for contentID in magentacontentIDs:
	try:
		magenta_data = {'channelid': contentID, 'type': '2', 'offset': '0', 'count': '-1', 'isFillProgram': '1', 'properties': '[{"name":"playbill","include":"ratingForeignsn,id,channelid,name,subName,starttime,endtime,cast,casts,country,producedate,ratingid,pictures,type,introduce,foreignsn,seriesID,genres,subNum,seasonNum"}]', 'endtime': endtime, 'begintime': starttime}
		playbill = magentaSession().post(magenta_data_url, json=magenta_data, headers=magenta_header, timeout=15).json().get('playbilllist', [])
		for item in playbill:
			start = item.get('starttime')
			end = item.get('endtime')
			if start and end:
				start = start.split(' UTC')[0].replace(' ', '').replace('-', '').replace(':', '')
				end = end.split(' UTC')[0].replace(' ', '').replace('-', '').replace(':', '')
			try: picture = item['pictures'][1]['href']
			except (KeyError, IndexError): picture = ''
			try: director = item['cast']['director']
			except (KeyError, IndexError): director = ''
			try: producer = item['cast']['producer']
			except (KeyError, IndexError): producer = ''
			try: actor = ", ".join([i["castName"] for i in item.get('casts') or []])
			except (KeyError, TypeError): actor = ""
			date = item.get('producedate')
			if date: date = date.split('-')[0]
			country = item.get('country')
			if country: country = country.upper()
			agerating = item.get('ratingid')
			if agerating == '-1': agerating = ''
			add_programme(contentID, item.get('name'), start, end, item.get('introduce'), country, picture, item.get('subName'), item.get('genres'), date, item.get('seasonNum'), item.get('subNum'), agerating, director, producer, actor)
	except Exception as e:
		print(f"[WARN] MagentaTV EPG für Sender {contentID} übersprungen: {e}")

epg.append('\n</tv>\n')

with open(guide_dest, "w") as k:
	k.write("".join(epg))
with open(guide_dest, 'rb') as f_in, gzip.open(guidegz_dest, 'wb') as f_out:
	f_out.writelines(f_in)
