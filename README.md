NEED MOSQUITTO, PYTHON, AND NTTTCP TO RUN!!!!!!!!!!!!

start capturing in wireshark on wifi before any of this

to set up, open powershell terminal and cd to directory where your mosquitto is installed
then paste .\mosquitto.exe -v

you should be getting a starting message with local only mode. open a new terminal and paste:
pythin cloud_api_server.py
this will start the server up

then open a third terminal and start testing sensors with:
python mqtt_sensor.py living_room
**you can replace living room with any choice of sensor, including bedroom, living_room, kitchen...any frmo the mqtt_sensor.py file

open final terminal and enter:
python ntttcp_integration.py
