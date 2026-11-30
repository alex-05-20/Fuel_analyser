import tempfile
import unittest
from pathlib import Path
from datetime import date,datetime,timedelta
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from src.ingestion.news_sources import collect,PARIS,SOURCES
from src.processing.news_events import select_events
from src.analytics.news_refresh import refresh,claim
from src.analytics.news_summary import validate
from src.storage.news_edition import publish,read

DAY=date(2026,11,28)
NOW=datetime(2026,11,28,12,tzinfo=PARIS)

def article(age=0, publisher="Reporterre", title="Carburant en France"):
    return dict(date=(DAY-timedelta(days=age)).isoformat(),publisher=publisher,title=title,
                evidence="Diesel supply in France is constrained.",url=f"https://example.org/{publisher}/{age}")

class NewsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.collect=self.enterContext(patch("src.analytics.news_refresh.collect",return_value=[article()]))
        self.ai=self.enterContext(patch("src.analytics.news_refresh.summarize",return_value=[]))

    def test_news_ac_01(self):
        result,_=refresh(self.root,now=NOW)
        code="from pathlib import Path\nfrom src.analytics.news_view import render\nrender(Path("+repr(str(self.root))+"))"
        with patch("src.analytics.news_view.refresh",return_value=(result,"")) as call:
            app=AppTest.from_string(code).run()
            self.assertFalse(app.exception)
            self.assertEqual([s.value for s in app.subheader],["Source articles","What could change pump prices?"])
            self.assertTrue(any(link.label == "Carburant en France" for link in app.get("link_button")))
            app.button[0].click().run()
            self.assertTrue(call.call_args.args[-1])

    def test_news_ac_02(self):
        groups=select_events([article(i) for i in [0,29,30,-1]]+[article()|{'date':''}],DAY)
        self.assertEqual([g[0]['date'] for g in groups],['2026-11-28','2026-10-30'])

    def test_news_ac_03(self):
        refresh(self.root,now=NOW)
        self.assertEqual({c.args[0] for c in self.collect.call_args_list},set(SOURCES))
        self.assertEqual(select_events([article(title="Sport")|{'evidence':'Football'}],DAY),[])

    def test_news_ac_04(self):
        item=article()|dict(territory="France",fuel="E10")
        self.assertEqual(select_events([item],DAY)[0],[item])

    def test_news_ac_05(self):
        groups=select_events([article(),article(),article(publisher="Service Public"),article(title="Carburant en France : adoption") | {"url":"https://example.org/adoption"}],DAY)
        self.assertEqual(sorted(map(len,groups)),[1,2])

    def test_news_ac_06(self):
        rss=b"<rss><channel><item><title>Carburant</title><link>https://www.service-public.gouv.fr/a</link><pubDate>Fri, 27 Nov 2026 12:00:00 GMT</pubDate></item></channel></rss>"
        with patch("src.ingestion.news_sources.fetch",side_effect=[rss,b"no primary text"]):
            self.assertEqual(collect("Service Public",SOURCES["Service Public"])[0]['legal_status'],'Status unverified')
        with patch("src.ingestion.news_sources.fetch",side_effect=[rss,b'https://www.legifrance.gouv.fr/jorf/id/JORFTEXT123','JORF n° 0012 du 1 janvier 2027. Le texte entre en vigueur le 1 janvier 2027.'.encode()]):
            row=collect("Service Public",SOURCES["Service Public"])[0]
            self.assertEqual(row['effective_date'],'1 janvier 2027')

    def finding(self):
        return dict(source=0,quote="Diesel supply in France is constrained.",fact="French diesel supply is constrained.",impact="Reduced supply could increase prices.")
    def test_news_ac_07(self):
        row=self.finding()
        self.assertEqual(validate([row],[article()])[0]['url'],article()['url'])
        self.assertEqual(validate([row|{'quote':'fabricated'},row|{'source':99}],[article()]),[])
    def test_news_ac_08(self):
        self.assertEqual(validate([self.finding()|{'impact':''}],[article()])[0]['impact'],'Impact uncertain')
    def test_news_ac_09(self):
        self.assertEqual(validate([self.finding()|{'impact':'Prices will rise by 10 cents.'}],[article()]),[])
    def test_news_ac_10(self):
        self.collect.side_effect=OSError()
        refresh(self.root,now=NOW)
        refresh(self.root,now=NOW)
        self.assertEqual(self.collect.call_count,len(SOURCES))
        refresh(self.root,now=NOW+timedelta(days=1))
        self.assertEqual(self.collect.call_count,2*len(SOURCES))
    def test_news_ac_11(self):
        refresh(self.root,now=NOW)
        refresh(self.root,manual=True,now=NOW)
        with claim(self.root/'data/news/refresh.lock'):
            self.assertIn('Another visitor',refresh(self.root,manual=True,now=NOW)[1])
        self.assertEqual(self.collect.call_count,2*len(SOURCES))
    def test_news_ac_12(self):
        self.collect.side_effect=OSError()
        self.assertEqual(refresh(self.root,now=NOW)[0],{})
        publish(self.root/'assets/news/offline.json',{'as_of':'yesterday'})
        self.assertEqual(refresh(self.root,manual=True,now=NOW)[0]['as_of'],'yesterday')
    def test_news_ac_13(self):
        previous={'as_of':'previous','findings':[{'url':'old'}]}
        publish(self.root/'data/news/edition.json',previous)
        self.ai.side_effect=OSError()
        edition,_=refresh(self.root,now=NOW)
        self.assertEqual(edition['previous_summary'],previous)
        self.assertTrue(edition['events'])
    def test_news_ac_14(self):
        self.collect.side_effect=[OSError()] + [[] for _ in range(len(SOURCES)-1)]
        self.assertIn('Partial',refresh(self.root,now=NOW)[1])
        self.collect.side_effect=None
        self.collect.return_value=[]
        edition,notice=refresh(self.root,manual=True,now=NOW)
        self.assertEqual((edition['events'],notice),([],''))
    def test_news_ac_15(self):
        path=self.root/'edition.json'
        publish(path,{'findings':[{'url':'old'}]})
        with patch('src.storage.news_edition.os.replace',side_effect=OSError()),self.assertRaises(OSError):
            publish(path,{'findings':[{'url':'new'}]})
        self.assertEqual(read(path),{'findings':[{'url':'old'}]})


