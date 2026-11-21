#!/bin/bash
#  List log entries that have been generated within the last hour.
#  Robot must be in PREP mode
#
cd ${CHARLIE_HOME}

rm -rf logs
# NOTE: time on the robot is Bejing time.
#       return everything from the last 15 hours.
DATE=`date +"%Y%m%d-%H%M%S"`
echo $DATE
ssh ${BOOSTER} <<!
  rm -fr /home/booster/Downloads/logs
  mkdir -p /home/booster/Downloads/logs
  chmod 777 /home/booster/Downloads/logs
  booster-cli log -st $DATE -o /home/booster/Downloads/logs
  exit
!
rsync -r ${BOOSTER}:/home/booster/Downloads/logs .
cd logs
unzip *.zip
find . -name "*.log"
