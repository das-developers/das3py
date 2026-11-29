# No she-bang here because we want the test target to pick the python version

import sys
import das3
import json

pout = sys.stdout.write

# Some sample nodes:
#
#

def test_load(sUri, sLocation):

	try:
		dNode = das3._das3.get_node(sUri, None, sLocation)
		
	except das3._das3.Error as e:
		sMsg = str(e)
		i = sMsg.find("\n")
		if i != 1:
			sMsg = sMsg[:i]
		pout(" [FAILED]\n")
		print(sMsg)
		return False

	s = json.dumps(dNode, ensure_ascii=False, indent=2, sort_keys=True)
	pout(" (type is: %s) "%dNode['type'])
	pout(" [PASSED]\n")	
	return True


def test_name(node, sWantName, sWhat):
	"""A node's name is the key its parent lists it under, or None, and its
	label is the node's own text.  Labels are the servers' to change, so only
	check one is there."""
	if node.name != sWantName:
		pout(" [FAILED]\n")
		print("%s %s: name is %r, expected %r"%(sWhat, node.path, node.name, sWantName))
		return False
	if (sWantName is not None) and not node.path.endswith(sWantName):
		pout(" [FAILED]\n")
		print("%s %s: path doesn't end in the name %r"%(sWhat, node.path, sWantName))
		return False
	if not node.label:
		pout(" [FAILED]\n")
		print("%s %s: no label"%(sWhat, node.path))
		return False
	return True


def main(argv):
	
	pout("Testing: DasCatalog functions\n")
	
	sSite = "tag:das2.org,2012:das/site/uiowa"
		
	# Get a standalone item give it what ever name we want
	sLoc = 'https://das2.org/catalog/das/site/uiowa/cassini/ephemeris/dione/das2.json'
	pout("   Test 1: Load direct URL %s"%sLoc)
	sId = "magnetospheric/dione/cassini/ephemeris"
	
	if not test_load(sId, sLoc): return 13
	
	# Get something from the root volume
	sId = "tag:das2.org,2012:site:/uiowa/juno/wav/survey"
	pout("   Test 2: Load path URI: %s"%sId)
	
	if not test_load(sId, None): return 13

	# Names and labels, by path, as a stub and after loading it, and by URL
	sId = "site:/uiowa/cassini/rpws"
	pout("   Test 3: Node names and labels under %s"%sId)
	rpws = das3.get_node(sId)
	if not test_name(rpws, "rpws", "By path"): return 13
	survey = rpws['survey']
	if not test_name(survey, "survey", "Stub"): return 13
	survey.load()
	if not test_name(survey, "survey", "Loaded stub"): return 13
	if das3.get_node(None).name is not None:
		pout(" [FAILED]\n")
		print("The catalog root has a name: %r"%das3.get_node(None).name)
		return 13
	pout(" [PASSED]\n")

	sLoc = 'https://das2.org/catalog/das/site/uiowa/cassini/rpws.json'
	pout("   Test 4: Node names and labels from %s"%sLoc)
	rpws = das3.get_node("cassini/rpws", sLoc)
	if not test_name(rpws, None, "By URL"): return 13
	survey = rpws['survey']
	if not test_name(survey, "survey", "Stub"): return 13
	survey.load()
	if not test_name(survey, "survey", "Loaded stub"): return 13
	pout(" [PASSED]\n")

	pout("\nAll Catalog Tests passed\n\n")
	return 0
	
	
	
if __name__ == '__main__':
	sys.exit(main(sys.argv))
