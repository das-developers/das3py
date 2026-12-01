"""Logins: the credentials file, and when the prompt may be used.

Offline.  das2C sends logins only over https, so the server here, plain
http on 127.0.0.1, is one a login must never be sent to: the prompt must
not even be asked.  The prompt's own path, an https server asking for a
login, is checked by hand against a real server.

The credentials file is a temporary one; the user's own is never touched.
"""

from __future__ import print_function
import os
import sys
import base64
import shutil
import tempfile
import threading
import subprocess
import unittest

try:
	from http.server import BaseHTTPRequestHandler, HTTPServer
except ImportError:
	from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer

import das3
import _das3


def _basic(sUser, sPass):
	return base64.standard_b64encode(
		('%s:%s' % (sUser, sPass)).encode('utf-8')
	).decode('ascii')


class _Handler(BaseHTTPRequestHandler):
	"""Every GET is refused with a 401 asking for a login in realm 'test'"""
	def do_GET(self):
		self.server.lAuth.append(self.headers.get('Authorization'))
		self.send_response(401)
		self.send_header('WWW-Authenticate', 'Basic realm="test"')
		self.send_header('Content-Length', '0')
		self.end_headers()

	def log_message(self, *args):
		pass


# Child pythons run from the repository root, whose das3/ sources would
# shadow the installed package being tested
_NOCWD = (
	"import sys, os\n"
	"sys.path = [p for p in sys.path if p not in ('', '.', os.getcwd())]\n"
)


class TestAuth(unittest.TestCase):

	@classmethod
	def setUpClass(cls):
		cls.server = HTTPServer(('127.0.0.1', 0), _Handler)
		cls.server.lAuth = []
		cls.base = 'http://127.0.0.1:%d' % cls.server.server_address[1]
		cls.thread = threading.Thread(target=cls.server.serve_forever)
		cls.thread.daemon = True
		cls.thread.start()
		cls.tmp = tempfile.mkdtemp(prefix='das3_auth_')
		cls.creds = os.path.join(cls.tmp, 'creds')

	@classmethod
	def tearDownClass(cls):
		das3.auth_prompt(True)
		cls.server.shutdown()
		cls.server.server_close()
		shutil.rmtree(cls.tmp, ignore_errors=True)

	def test_no_login_over_http(self):
		"""Plain http: no prompt, no login sent, even one das3 holds"""
		lCalls = []
		def fPrompt(*args):
			lCalls.append(args)
			return ('alice', 'secret')
		das3.auth_prompt(fPrompt)
		das3.auth_set(self.base, 'test', _basic('alice', 'secret'))

		self.server.lAuth[:] = []
		self.assertRaises(_das3.AuthError, das3.read_http, self.base + '/x')
		self.assertEqual(lCalls, [])
		self.assertTrue(self.server.lAuth)
		self.assertEqual([s for s in self.server.lAuth if s], [])

	def test_prompt_type(self):
		"""auth_prompt() takes a callable, True, False or None"""
		self.assertRaises(TypeError, _das3.auth_prompt, 'not callable')
		das3.auth_prompt(False)
		das3.auth_prompt(None)
		das3.auth_prompt(True)
		das3.auth_prompt(lambda *a: None)

	def test_file(self):
		"""Logins saved go to the file, and another process reads them"""
		self.assertEqual(das3.auth_load(self.creds), 0)   # no file yet
		das3.auth_set('https://example.org/das/server', 'realm one', _basic('a', 'b|c'))
		das3.auth_set('https://example.org:8443', 'realm two', _basic('d', 'e'))
		self.assertGreaterEqual(das3.auth_save(), 2)
		self.assertTrue(os.path.isfile(self.creds))

		sCode = _NOCWD + (
			"import das3\n"
			"print(das3.auth_load(sys.argv[1]))\n"
		)
		sOut = subprocess.check_output([sys.executable, '-c', sCode, self.creds])
		self.assertGreaterEqual(int(sOut.decode('ascii').split()[-1]), 2)

	def test_ask_without_terminal(self):
		"""das3's own prompt declines when there is no one to ask"""
		sCode = _NOCWD + (
			"import das3\n"
			"print(das3.auth_ask('https://h', 'r', None, None))\n"
		)
		with open(os.devnull, 'rb') as fNull:
			sOut = subprocess.check_output([sys.executable, '-c', sCode], stdin=fNull)
		self.assertEqual(sOut.decode('ascii').split()[-1], 'None')


if __name__ == '__main__':
	unittest.main()
