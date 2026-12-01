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

import os
import os.path
import sys
import _das3

# Names the package re-exports.  Helpers, stdlib imports and module
# globals stay out of 'from das3.auth import *'.
__all__ = [
	'auth_set',
	'auth_load',
]


def auth_set(sBaseUrl, sRealm, sHash, tGetParam=(None,None)):
	"""Set an authentication hash to be sent to remote servers when certain
	conditions are met.
	
	The hash is sent to any URL on the same server (scheme, host and port)
	that asks for a login in the given realm, and to no other.
	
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
	"""Load authentication hashes from a pipe delimited disk file.
	
	Each line of the file should contain a single hash to load.  Lines are
	formated with pipe, '|',  delimiters.  The hash itself may contain
	pipes as all non-whitespace after the fourth pipe is taken as the hash
	value.
	
	
	    URL | Realm | Key | Param | Hash 
	
	Key and Param are ignored and may be blank: one login covers every
	dataset on a server and realm.  Two adjacent delimiters, or two
	delimiters containing only whitespace indicate a blank field.
	
	:param sFile: If none, then the location $HOME/.das2_auth is read on Linux
	       and MacOS.  A suitable default for Windows has not been selected.
	
	:rtype: The number of authentication hashes loaded.
	"""
	
	if sFile is None:
		sHome = os.getenv('HOME')
		if sHome == None:
			sHome = os.getenv('USERPROFILE')
			if sHome == None:
				raise EnvironmentError("Can't find account home directory")
			
		sFile = "%s/.das2_auth"%sHome
	
	if not os.path.isfile(sFile):
		sys.stderr.write("Can't open %s\n"%sFile)
		return 0
		
	fIn = open(sFile, 'r')
	
	nLine = 0
	nLoaded = 0
	for sLine in fIn:
		nLine += 1
		sLine = sLine.strip()
		if len(sLine) == 0:
			continue
			
		lLine = sLine.split('|')
		
		if len(lLine) < 5:
			raise ValueError(
				"%s, line %d: Two few entries, expected 5 fields:"
				"' URL; Realm; Key; Param; Hash ', where Key and "
				"Param may be an empty string"%(sFile, nLine))
		
		if len(lLine) > 5:    # In case hash contains '|' charaters
			lLine[4] = '|'.join(lLine[4:])
	
		lLoad = [s.strip() for s in lLine]
		
		auth_set(lLoad[0], lLoad[1], lLoad[4])
			
		nLoaded += 1
			
	fIn.close()
	return nLoaded	
