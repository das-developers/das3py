# The MIT License
#
# Copyright 2019 Chris Piker
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Logins for servers that want them.

A login belongs to a server and a realm, the name the server gives for the
data it protects.  It is sent to any URL on that server that asks for that
realm.  Logins come from three places:

* auth_set(), from the program itself
* auth_load(), from a credentials file, by default the one das_fetch uses
* the prompt, see auth_prompt(), which asks the person running the program

auth_save() writes them back to the file.
"""

import sys
import getpass
import _das3

# Names the package re-exports.  Helpers, stdlib imports and module
# globals stay out of 'from das3.auth import *'.
__all__ = [
	'auth_set',
	'auth_load',
	'auth_save',
	'auth_prompt',
	'auth_ask',
]

try:
	_input = raw_input   # python 2
except NameError:
	_input = input


def auth_set(sBaseUrl, sRealm, sHash, tGetParam=(None,None)):
	"""Set an authentication hash to be sent to remote servers when certain
	conditions are met.

	The hash is sent to any URL on the same server (scheme, host and port)
	that asks for a login in the given realm, and to no other.  auth_save()
	writes it to the credentials file.

	:param sBaseUrl: Any URL on the server, for example the das2 server
	        path 'https://zeus.physics.uiowa.edu/das/server'.  Only the
	        scheme, host and port are kept.

	:param sRealm: The security realm string provided to server to match
	        for this authentication hash.

	:param sHash: The hash to send.  Most servers, including das2 pyServer
           are looking for an HTTP Basic Authentication hash which built as
			  follows.  Make the string 'USERNAME:PASSWORD' where ':' is a
			  literal colon and encode it using the base64 algorithm.  The
			  standard_b64encode() function from the base64 module can be used
			  to perform this task

	:param tGetParam: Ignored.  Accepted so that existing calls keep
	        working; one login covers every dataset on a server and realm.

	:rtype: None
	"""
	_das3.auth_set(sBaseUrl, sRealm, sHash)


def auth_load(sFile=None):
	"""Read logins from a credentials file.

	The default file is the one das_fetch, das3_info and das3_cdf keep:
	'creds' in the .das directory under your home directory, or under
	DAS_USERDIR if that is set.  Logins saved by any of them are then sent
	by das3 as well.  The file is also where auth_save() writes.

	das3 reads no file unless this is called.

	:param sFile: The file to read instead of the default.
	:returns: The number of logins read.  A file that does not exist yet
	        holds none.
	:raises _das3.Error: If the file can't be read, or if other users can
	        read it.
	"""
	(sPath, nLoaded) = _das3.auth_store(sFile)
	return nLoaded


def auth_save():
	"""Write logins to the credentials file.

	The file is the one given to auth_load(), or the default one if
	auth_load() was not called.  The file is merged with, not replaced, so
	logins other programs saved there are kept.  A password typed at the
	prompt is written only once a server has taken it, so a mistyped one is
	not saved.

	:returns: The number of logins in the file afterward.
	:raises _das3.Error: If the file can't be written.
	"""
	return _das3.auth_save()


def _canAsk():
	"""Is there someone to ask?  A Jupyter kernel forwards input() and
	getpass() to the notebook; otherwise there has to be a terminal.  A
	script run by cron or a batch system has neither, and then a server that
	wants a login is refused one instead of waiting on input forever."""
	if 'IPython' in sys.modules:
		try:
			from IPython import get_ipython
			ip = get_ipython()
			if (ip is not None) and (getattr(ip, 'kernel', None) is not None):
				return True
		except Exception:
			pass
	try:
		return (sys.stdin is not None) and sys.stdin.isatty()
	except Exception:
		return False


def auth_ask(sServer, sRealm, sUrl, sMessage):
	"""das3's login prompt, the one auth_prompt() sets by default.

	Asks for a user name with input() and a password with getpass(), which
	work in a terminal and in a Jupyter notebook.  A blank user name
	declines.  A program with its own prompt can call this one as a
	fallback.

	:param sServer: The server asking, 'https://host' or 'https://host:port'
	:param sRealm: The realm it named, or None
	:param sUrl: The request it was answering, or None
	:param sMessage: Why the user is being asked again, or None
	:returns: (user, password), or None to decline
	"""
	if not _canAsk():
		return None

	if sRealm:
		print("%s asks for a login for '%s'" % (sServer, sRealm))
	else:
		print("%s asks for a login" % sServer)
	if sMessage:
		print(sMessage)

	# End of input means no one is there.  isatty() can't be relied on to
	# say so: on Windows the NUL device is a character device and claims
	# to be a terminal.
	try:
		sUser = _input("User name (blank to cancel): ").strip()
		if not sUser:
			return None
		sPass = getpass.getpass("Password: ")
	except EOFError:
		return None
	return (sUser, sPass)


def auth_prompt(fPrompt=True):
	"""Choose how das3 asks for a login when a server wants one.

	das3 asks with auth_ask() unless told otherwise.  The person is asked
	only when the server refuses the logins das3 already has, if any.

	:param fPrompt: True for auth_ask(); False or None to ask no one, so a
	        server that wants a login is refused one; or a function of your
	        own, called as fPrompt(server, realm, url, message) and returning
	        (user, password) or None, as auth_ask() does.  An exception it
	        raises is raised by the request that asked, so Ctrl-C, or
	        interrupting a notebook kernel, cancels the request.
	:rtype: None
	"""
	if fPrompt is True:
		fPrompt = auth_ask
	elif fPrompt is False:
		fPrompt = None
	_das3.auth_prompt(fPrompt)


auth_prompt(True)
