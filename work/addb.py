p='tools/in_words.txt'; s=open(p,encoding='utf8',newline='').read(); nl='\r\n' if '\r\n' in s else '\n'
add="""
# Coaches that meet a train and are printed inside its column: they were taken out of the train, and here they are as what they are.
# p. 260, table 12: "Via Illini Coach Company. (See Note.) Wabash tickets reading to or from Champaign and Urbana will be honored via the Illini Coach Co. through Tolono."
rail 260 bus Illini Coach Company = Tolono, IL > Champaign, IL > Urbana, IL: D 4:09a 4:29a 4:34a, 12:50p 1:10p 1:15p, 3:00p 3:20p 3:25p, 10:21p 10:41p 10:46p
rail 260 bus Illini Coach Company = Urbana, IL > Champaign, IL > Tolono, IL: D 3:15a 3:34a 3:55a, 11:57a 12:17p 12:37p, 2:08p 2:28p 2:48p, 9:19p 9:39p 10:04p
# pp. 413 and 414: "connecting motor coach service via Laurel and Jessup". Printed is only the time at Fort Meade; the other end is reckoned from the train that it meets in Laurel.
rail 413 bus Baltimore & Ohio Railroad = Fort George Meade, MD > Laurel, MD: D 6:30a ~17, W 7:00a ~20, D 10:05a ~20, 11:35a ~20, X 2:30p ~20, D 2:50p ~20, 4:25p ~20, W 4:30p ~20, X 5:40p ~20, D 7:05p ~20, 8:55p ~20, 10:30p ~20
rail 413 bus Baltimore & Ohio Railroad = Laurel, MD > Fort George Meade, MD: D ~7:25a 7:45a, X ~7:43a 8:00a, D ~11:05a 11:25a, ~12:40p 1:00p, ~3:35p 3:55p, X ~5:15p 5:35p, W ~6:35p 6:55p, D ~8:05p 8:25p, ~9:50p 10:10p, ~11:35p 11:55p
# p. 754, table 48, sign u: "daily, via Airline Motor Coaches bus - rail tickets honored".
rail 754 bus Airline Motor Coaches = Troup, TX > Tyler, TX: D 8:55a 9:35a, 5:00p 5:40p, 8:30p 9:10p
rail 754 bus Airline Motor Coaches = Tyler, TX > Troup, TX: D 7:55a 8:30a, 3:55p 4:35p, 6:35p 7:15p
# p. 755, table 51, sign ":": "Passengers handled by East Texas Motor Coaches".
rail 755 bus East Texas Motor Coaches = Phelps, TX > Huntsville, TX: D 12:20p 12:40p, 1:30p 1:45p
rail 755 bus East Texas Motor Coaches = Huntsville, TX > Phelps, TX: D 11:35a 11:59a, 12:45p 1:05p
# pp. 876 and 877, table 9: "Bisbee Junc. (Bus)", "Bisbee (Bus)"; whose bus is not said.
rail 876 bus - = Bisbee Junction, AZ > Bisbee, AZ: D 2:42a 3:02a, 5:15a 5:35a, 7:58a 8:18a, 2:17p 2:37p, 3:07p 3:27p, 10:52p 11:12p
rail 876 bus - = Bisbee, AZ > Bisbee Junction, AZ: D 2:12a 2:32a, 4:45a 5:05a, 7:28a 7:48a, 1:40p 2:07p, 2:42p 3:02p, 10:22p 10:42p
"""
if 'Illini' not in s: open(p,'w',encoding='utf8',newline='').write(s.rstrip()+nl+add.replace('\n',nl))
