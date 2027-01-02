#!/bin/bash
# Force rebuild of the af the Irish agent project
# by removing build artifacts and incremental markers.
#
# NOTE: Stop anything running with STOP button on the toolbar.
#
BUILD=${CHARLIE_HOME}/robot/Irish/build
cd $BUILD
rm -f *.agent
rm -f changes.json

BUILD=${CHARLIE_HOME}/robot/Navigator/build
cd $BUILD
rm -f *.agent
rm -f changes.json

