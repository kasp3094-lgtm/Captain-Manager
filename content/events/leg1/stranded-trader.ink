// Mayday from the Sable Wren: the first patrol encounter.
//
// An independent hauler says her drive is dead and asks for help. She isn't quite lying and
// she isn't telling the truth: the Wren is waiting to take on smuggled cargo, and the "dead"
// coupling is only worn. What the captain finds depends on how they come in; every ending
// trades one meter against another.
//
// The captain leads it from their chair on the bridge. Before each decision they can ask people what
// they think (#advice) and then decide on a screen of their own (#brief, #decide). The captain never
// speaks: the choices are their words. Lines without #speaker are narration. What is marked #trait: is only
// there for a captain with that trait (content/crew/captain.yaml). Tags and functions are explained in
// content/events/README.md.

// The captain went down to the hangar for the boarding party,
VAR in_person = false
// and across with them.
VAR went_across = false

-> mayday

=== mayday ===
The captain has the conn. #speaker:quartermaster #situation:adrift
Distress call, Captain, ten minutes old. An independent hauler, the Sable Wren, out of Tamsin. #speaker:ashford
She reports a dead drive coupling and a coolant leak. Three people aboard. Eleven thousand kilometres off our track, on the edge of the Belt. #speaker:ashford
Playing it now, {sir()}. #speaker:comms-rating
"Any Navy vessel, this is the Sable Wren. Our drive's dead and we're bleeding coolant. We need a coupling and forty litres of coolant, that's all. Please. There's a kid aboard." #speaker:varga
One more thing, Captain. The navigator's night log has her transponder at that same spot since 0300. #speaker:ashford
Five hours adrift, and she didn't call anyone until there was a warship in range. #speaker:ashford
-> answer

= answer
Sable Wren, independent hauler. Three aboard, one a child. #brief
Reports her drive dead and coolant leaking. #brief
On the edge of the Belt since 0300. No call until we came into range. #brief
First position report due at Fort Marrow at 1800. #brief
Rocks on three sides of her. You would hide there too. #brief #trait:battle-tested
No leak alarm behind her voice. They are loud. #brief #trait:engine-room-ears
Varga of Tamsin. She never asks the Navy for help. #brief #trait:knows-the-reach
She said what she needs before she said who is hurt. #brief #trait:ear-for-a-lie
A leak like that gives her four hours. It has been five. #brief #trait:first-across
Ignoring a Mayday ended your cousin's career. #brief #trait:friends-in-high-places
Regulations say we help any ship in distress. They also say a patrol keeps to its schedule. If we go, I'd go quietly: listen first, then knock. #advice #speaker:okafor
A ship that waits for a warship before she cries for help is very polite, or very sure who she wants to meet. I'd go in with the guns warm. #advice #speaker:sethi
There's a kid aboard, Captain. If we're wrong about them, we can say sorry. If we're late, we can't. #advice #speaker:ashford
Coolant burns don't wait. Get me there fast. And I'd like them to meet me before they meet Lieutenant {last("sethi")}. #advice #speaker:moreau
The whole mess deck has heard about that call, Captain. They'll want to know what sort of captain they've got. #advice #speaker:delgado
Do we answer the call? #decide

* [Play me the call again. #ask]
    "…we're bleeding coolant. We need a coupling and forty litres of coolant, that's all. Please." #speaker:varga
    That hum behind her, Captain? That's a heat pump at full load. Somebody over there has plenty of power. #speaker:comms-rating
    -> answer
+ [Best speed. We answer the call. #for:ashford,moreau]
    ~ fx("crew", 2)
    ~ fx("highCommand", -1)
    Helm, come about. Best speed for the Sable Wren. #speaker:ashford
    -> contact_open
+ [Battle stations first. Active sensors, weapons warm. Then we answer. #for:sethi]
    ~ fx("rel.sethi", 3)
    ~ fx("fatigue", 4)
    ~ fx("readiness", 1)
    Battle stations, aye. Now we're talking. #speaker:sethi
    -> contact_armed
+ [Go in quiet. Passive sensors only, and let's see who else is out there. #for:okafor]
    ~ fx("rel.okafor", 2)
    ~ fx("highCommand", -2)
    Rig for silent running. At this pace it'll take three hours, Captain. #speaker:okafor
    -> contact_quiet
+ [Log it, pass it to Fort Marrow, and keep to our schedule.]
    ~ fx("highCommand", 3)
    ~ fx("crew", -4)
    ~ fx("rel.moreau", -5)
    -> ignored

=== contact_open ===
We're in range, {sir()}. The Wren is answering. #speaker:ashford #situation:in-range
Navy! Thank the stars. Just float the coupling and the coolant over and we'll be out of your way. No need to come aboard. #speaker:varga
Bridge, engineering. I've been looking at her heat, Captain. A failed coupling bleeds coolant hot; you'd see it from here. #speaker:holm
Her drive section is cold. Stone cold. #speaker:holm
Sable Wren wants the parts floated across. Nobody aboard. #brief
Drive section stone cold. A new failure would still be hot. #brief
Parts: 300 credits. Boarding party: one hour. #brief
She keeps turning the same side to us. On purpose. #brief #trait:battle-tested
She said "no need to come aboard" before you asked. #brief #trait:ear-for-a-lie
Either they fixed it themselves, or it never broke. Let me talk to their engineer, Captain. Two minutes, and I'll know which. #advice #speaker:holm
A master who won't have the Navy aboard has a reason. We have every right to inspect her, and I would. #advice #speaker:okafor
They want our spares and not our company. I'd send them both. #advice #speaker:sethi
They asked for help and gave us a list. Give them what's on it. We can be suspicious afterwards. #advice #speaker:moreau
Three hundred credits, Captain, and I sign for it. That's cheap. An inspection is two days of paper. #advice #speaker:haas
What do we send across? #decide

* [Send the parts over. They asked for help, not questions. #cost:budget:300 #for:moreau,haas]
    ~ fx("budget", -300)
    ~ fx("crew", 2)
    ~ fx("rel.moreau", 2)
    ~ fx("rel.okafor", -3)
    ~ flag("wren_helped")
    -> helped
* [We'll bring the parts ourselves: the cutter, with a marine escort. #for:sethi]
    ~ fx("rel.mensah", 2)
    A marine escort for a box of spares. They'll love that. #speaker:sethi
    -> boarding_party
* [Tell them to stand by for inspection. #for:okafor]
    ~ fx("rel.okafor", 3)
    ~ fx("highCommand", 1)
    Inspection? We're a hauler, Captain, not a gunrunner! …Fine. Fine. Come aboard. #speaker:varga
    -> boarding_party
* [Have the Chief Engineer talk their engineer through the repair. #req:rel.holm>=trusted #for:holm]
    -> holm_asks
* [Talk to her yourself, one Tamsin voice to another. #trait:knows-the-reach]
    -> tamsin_talk

=== holm_asks ===
Wren, this is the {ship()}'s chief engineer. Talk me through it. Which flange let go? #speaker:holm
…The, er. The big one. #speaker:varga
There isn't a big one. Captain, there is nothing wrong with that drive that a spanner wouldn't fix. #speaker:holm
~ fx("rel.holm", 3)
~ flag("wren_lie_caught")
-> boarding_party

=== tamsin_talk ===
You take the microphone yourself, and tell her which gallery you grew up in.
…Upper East? You're a {captain("family")}. From the pump shift. #speaker:varga
Then you know how it is. Halvard hires you, or Halvard owns you. There are crates in my hold, Captain. I'd sooner you heard it from me. #speaker:varga
~ fx("crew", 1)
~ fx("rel.okafor", -2)
~ flag("varga_told_us")
I hadn't realised that you knew these people, Captain. I would like to see those crates for myself. #speaker:okafor
-> boarding_party

=== helped ===
The cutter floats the crates across. Twenty minutes later, the Wren's drive lights up. #cut #situation:both-gone
Full burn, Captain, on a coupling we handed them twenty minutes ago. That drive was never dead. #speaker:holm
Second drive plume, bearing zero-four-zero! Something was sitting behind that rock, and it's leaving with her. #speaker:ashford
~ fx("highCommand", -1)
~ flag("wren_got_away")
We'll log it, Captain. Fort Marrow may want to know the Sable Wren's name. #speaker:okafor
-> END

=== contact_armed ===
The {ship()} closes at battle stations, active sensors sweeping every rock in range. #situation:in-range
Easy, Navy! We're a hauler, not a pirate! Point those somewhere else! #speaker:varga
Contact! Bearing zero-four-zero, out from behind that rock. She's lit her drive. She's running! #speaker:sethi #situation:runner-bolts
Fast boat, no transponder. Was hiding behind a rock. #brief
Running for the Belt. Among the rocks in ten minutes. #brief
In there she can turn, and we can't. #brief
Sable Wren lies still. Hasn't said a word about her. #brief
Nobody hides from a rescue for fun. Give me a straight run, Captain, and I'll have her. #advice #speaker:sethi
One ship in the hand. If we chase the other, the Wren has all the time in the world to lose whatever she's carrying. #advice #speaker:okafor
She's lighter than we are, and she knows those rocks. In there I can promise you forty minutes of near misses, and nothing else. #advice #speaker:tanaka
I could hail her, Captain. People do answer, sometimes. #advice #speaker:ashford
The runner, or the Wren? #decide

* [After her! #for:sethi]
    ~ fx("rel.sethi", 5)
    ~ fx("fatigue", 6)
    ~ fx("highCommand", -2)
    -> chase
* [Let her go. Hold the Wren where she is and prepare to board. #for:okafor,tanaka]
    ~ fx("rel.okafor", 2)
    Aye, Captain. She'll keep. #speaker:okafor
    -> boarding_party
* [Hail the runner. #for:ashford]
    Nothing, {sir()}. She isn't answering. …Gone into the rocks. #speaker:comms-rating
    -> boarding_party
* [One slug across her bow. You know how close it has to be. #trait:battle-tested]
    ~ fx("rel.sethi", 5)
    ~ fx("rel.okafor", -2)
    ~ fx("highCommand", -2)
    ~ fx("crew", 2)
    -> warning_shot

=== chase ===
The {ship()} comes about at full burn. The runner is faster, and her pilot knows the Belt. Forty minutes later the plot shows nothing but rock. #cut #situation:in-range
Lost her, Captain. But I have her drive signature now. If she ever shows herself again, we'll know her. #speaker:sethi
~ flag("runner_signature")
And the Wren has had forty minutes on her own. #speaker:okafor
-> boarding_party

=== warning_shot ===
The whole ship rings like a bell. Fifteen seconds later something too fast to see passes three hundred metres ahead of the runner. #cut #situation:runner-stopped
Railgun. One away, {sir()}, and the loader has the next one in. #speaker:sato
She's cut her drive. Captain, she has cut her drive! #speaker:sethi
~ flag("runner_caught")
We have opened fire on a boat that hadn't fired on us. It goes into the log the way it happened, Captain. #speaker:okafor
-> boarding_party

=== contact_quiet ===
Three hours of silent running. Then the passive array picks up two hulls, not one. #cut #situation:tether
The Wren, Captain, and something else, lying cold in the shadow of that rock. Small. No transponder. #speaker:sensor-supervisor
There's a line between them. They're moving cargo across. #speaker:sensor-supervisor
Second vessel beside the Wren. Small, cold, no transponder. #brief
Cargo going across, on a line between them. #brief
They don't know that we are here. #brief
The longer we watch, the more we can prove. I'd let them finish. #advice #speaker:okafor
Lights, guns and a loud voice. They'll never be closer together than they are now. #advice #speaker:sethi
So there never was a leak. I'd have gone in at full speed, Captain, with the spares under my arm. #advice #speaker:ashford
My people can be across in eight minutes. It goes better if nobody over there has had time to think. #advice #speaker:mensah
Do we show ourselves? #decide

* [Light them up and hail them both. Now. #for:sethi,mensah]
    ~ fx("highCommand", 2)
    ~ fx("rel.sethi", 1)
    ~ flag("wren_caught")
    The runner cuts the line and bolts for the rocks. The Wren, half her cargo still on it, goes nowhere. #situation:in-range
    -> boarding_party
* [Keep watching. I want to see what they're moving. #for:okafor]
    ~ fx("rel.okafor", 2)
    ~ flag("wren_caught")
    ~ flag("saw_the_crates")
    Long crates, {sir()}. Four… five. Going from the runner to the Wren. #speaker:sensor-supervisor
    When the {ship()} finally lights up, the runner cuts the line and bolts. The Wren, caught with the crates in her hold, goes nowhere. #situation:in-range
    -> boarding_party
* [Call her up, and ask how the leak is. #trait:ear-for-a-lie]
    ~ fx("rel.okafor", 4)
    ~ fx("highCommand", 2)
    ~ flag("wren_caught")
    ~ flag("saw_the_crates")
    ~ flag("varga_lied")
    -> on_the_record

=== on_the_record ===
You call the Wren as if you were still an hour out, and ask how the leak is.
Bad, Navy. It's bad. We've shut down the whole drive section. Just the parts, please, as fast as you can. #speaker:varga
They're still moving crates, {sir()}. While she's talking. #speaker:sensor-supervisor
On the record, with the time on it. That will stand up anywhere. #speaker:okafor
Remind me never to play cards with you, Captain. #speaker:ashford
When the {ship()} lights up, the runner cuts the line and bolts. The Wren, with the crates in her hold and a lie on the recorder, goes nowhere. #situation:in-range
-> boarding_party

=== ignored ===
Logged and passed to Fort Marrow, Captain. #speaker:ashford #situation:behind
An hour later, comms catches a tight beam from the Wren's position, meant for someone else. #cut
"Navy's gone. Bring her in." #speaker:varga
~ flag("wren_ignored")
By the book, Captain. Nobody can fault us for that. #speaker:okafor
And nobody can say we helped. #speaker:sethi
-> END

=== boarding_party ===
~ summon("mensah", "hangar")
~ summon("strand", "hangar")
The boarding party is mustering in the hangar, Captain. Lieutenant {last("mensah")} is asking for you. #speaker:okafor

* [Put the Lieutenant through.]
    Sergeant {last("strand")} leads, Captain, and I go with them. Six marines, sidearms and vacuum suits. #speaker:mensah
    -> rules
* [I'll see them off myself.]
    ~ in_person = true
    ~ fx("rel.mensah", 2)
    ~ fx("crew", 1)
    They'll like that. I have the conn, Captain. #speaker:okafor #goto:hangar
    Captain. We didn't expect you down here. Sergeant {last("strand")} leads, I go with them. Six marines, sidearms and vacuum suits. #speaker:mensah
    -> rules
* [Lead them across yourself. #trait:first-across]
    ~ in_person = true
    ~ went_across = true
    ~ fx("rel.mensah", 3)
    ~ fx("crew", 2)
    ~ fx("rel.okafor", -3)
    A captain's place is here. …I know. I have read your file. I have the conn, Captain. #speaker:okafor #goto:hangar
    There's a suit laid out for you, {sir()}. The Sergeant goes through that lock first and you go second. That part isn't up for discussion. #speaker:mensah
    -> rules

=== rules ===
Before we go: rules of engagement? #speaker:mensah

* [By the book. Weapons holstered unless they draw.]
    ~ fx("rel.mensah", 3)
    ~ fx("crew", 1)
    By the book, {sir()}. #speaker:strand
* [Weapons out. If anything moves wrong, put them on the deck.]
    ~ fx("rel.mensah", -2)
    ~ fx("rel.sethi", 2)
    ~ flag("wren_weapons_out")
    …Aye, {sir()}. #speaker:mensah
* [Take Doctor {last("moreau")} with you. If there really is a child aboard, I want them looked at.]
    { in_person:
        ~ summon("moreau", "hangar")
    }
    ~ fx("rel.moreau", 5)
    ~ fx("readiness", -1)
    ~ flag("moreau_boarded")
    On my way. Give me two minutes to grab a kit. #speaker:moreau

- (launched)
~ leave("mensah")
~ leave("strand")
~ leave("moreau")
{
- went_across:
    Eight minutes in the dark, knee to knee with six marines. Then the Wren's lock, and a smell of ice and old oil. #cut #situation:boarded
    Every crate in her hold says "mining equipment". You open the nearest one yourself. Power couplings, military grade, serial numbers ground off. #cut
    Three people stand against the bulkhead, with their hands where the Sergeant can see them. The one with the bandages is fifteen, if that. #cut
    Good to have you back, Captain. The Sergeant is still counting over there. Their master wants to talk to you. #speaker:okafor #goto:bridge
- in_person:
    The cutter launches, and the hangar goes quiet. The deck crew look at you, and then at the empty cradle. #cut
    They're across, Captain. The Sergeant will report to the bridge. #speaker:okafor #goto:bridge
- else:
    The cutter crosses. For twenty minutes nobody on the bridge says much. #cut
}
-> report

=== report ===
{ went_across:
    Sixty crates, {sir()}, counted twice. All of them like the one you opened. #speaker:strand #situation:boarded
- else:
    Captain, {last("strand")}. Three people aboard, like they said. No resistance. #speaker:strand #situation:boarded
    { has("varga_told_us"):
        She took us to the crates herself. Power couplings, military grade, serial numbers ground off. Sixty of them. #speaker:strand
    - else:
        Every crate in the hold says "mining equipment". They aren't. Power couplings, military grade, serial numbers ground off. Sixty crates. #speaker:strand
    }
}
{ has("runner_caught"):
    We have the runner as well, Captain. Two men and an empty hold. They have been told not to talk, and they are good at it. #speaker:mensah #situation:both-boarded
}
{
- has("moreau_boarded"):
    There is a child, Captain. A boy, fifteen, with coolant burns on both hands. They weren't lying about the leak, only about everything else. I've treated him. #speaker:moreau
- went_across:
    The boy got those burns from a coolant line. So there was a leak, one time. #speaker:strand
- else:
    And there's a boy. Fifteen, burns on both hands. So there was a leak, one time. #speaker:strand
}
{ not went_across:
    Their master wants a word with you, Captain. #speaker:strand
}
{ has("varga_lied"):
    You knew. When you called and asked about the leak, you knew. …Ilse Varga. I won't waste any more of your time, Captain. #speaker:varga
- else:
    Captain. Ilse Varga. The Wren's mine, and so is the debt on her. #speaker:varga
}
Halvard pays independents to haul what Halvard can't be seen hauling. We sit where we're told and wait. That's the job, or you lose your ship to the bank. #speaker:varga
The coupling really is going. The boy got burned trying to fix it. #speaker:varga
-> verdict

=== verdict ===
60 crates of military power couplings. Serial numbers ground off. #brief
{ has("saw_the_crates"):
    Came across from a boat that got away. We watched it. #brief
}
{ has("runner_caught"):
    We hold the boat that brought them. Her crew says nothing. #brief
}
Varga says Halvard hired her. Smuggling costs her the ship. #brief
{ has("wren_named_halvard"):
    Meant for a man at Fort Marrow, she says. Our home port. #brief
}
Boy of fifteen, burns on both hands. New coupling: 300 credits. #brief
Couplings of that grade feed a warship's guns. #brief #trait:battle-tested
That coupling needs two hours and good hands. #brief #trait:engine-room-ears
2,000 credits is what a family at Tamsin lives on. #brief #trait:knows-the-reach
Seize the cargo, arrest the crew, report it all. That's what the book is for, Captain: the days when you feel sorry for them. #advice #speaker:okafor
{ has("moreau_boarded"):
    I've had that boy's hands in mine. He needs a burns ward and his mother, not a cell. Take the crates. Leave them the ship. #advice #speaker:moreau
- else:
    Burns on both hands, and all we send him is marines? Take the crates if you must. Leave the boy his home. #advice #speaker:moreau
}
Somebody out there is short of sixty crates. A captain who brings in ship and crew gets asked along when we go and find them. #advice #speaker:sethi
My marines have seen what's in that hold. Whatever you decide, Captain, I'd like to be able to tell them why. #advice #speaker:mensah
If I may, Captain: two thousand credits would buy a lot of filters. A fine, one line in the log, and nobody has to write to High Command. #advice #speaker:haas
What happens to the Sable Wren? #decide

* [Ask Varga who the crates were for. #ask]
    A man at Fort Marrow. Never gave a name. Paid in Halvard scrip. That's all I know, and it's more than's healthy. #speaker:varga
    She looked at the recorder before she said "never gave a name". She knows it, and she is afraid of it. #trait:ear-for-a-lie
    ~ flag("wren_named_halvard")
    { trait("ear-for-a-lie"):
        ~ flag("varga_knows_the_name")
    }
    -> verdict
+ [Seize the cargo, arrest the crew, and report it all to Fort Marrow. #for:okafor,sethi]
    ~ fx("highCommand", 8)
    ~ fx("rel.okafor", 5)
    ~ fx("crew", 2)
    ~ fx("rel.moreau", -3)
    ~ flag("wren_seized")
    -> seized
+ [Seize the cargo, fix their drive and let them go. #cost:budget:300 #for:moreau]
    ~ fx("budget", -300)
    ~ fx("highCommand", 4)
    ~ fx("rel.moreau", 4)
    ~ fx("rel.okafor", -2)
    ~ flag("wren_seized")
    ~ flag("wren_let_go")
    -> let_go
+ [Fine them two thousand credits, and keep it off the record. #for:haas]
    ~ fx("budget", 2000)
    ~ fx("rel.okafor", -8)
    ~ fx("rel.mensah", -3)
    ~ flag("wren_fined_quietly")
    -> fined
+ [Fix their drive and let them go. We never saw any crates. #cost:budget:300]
    ~ fx("budget", -300)
    ~ fx("rel.moreau", 5)
    ~ fx("crew", 1)
    ~ fx("rel.okafor", -10)
    ~ flag("wren_let_go")
    ~ flag("covered_for_the_wren")
    -> covered
+ [Seize the cargo, and mend that coupling with your own hands. #trait:engine-room-ears #for:moreau]
    ~ fx("highCommand", 4)
    ~ fx("crew", 4)
    ~ fx("rel.holm", 4)
    ~ fx("rel.moreau", 4)
    ~ fx("rel.okafor", -3)
    ~ flag("wren_seized")
    ~ flag("wren_let_go")
    -> mended
+ [Seize the cargo. The boy goes to our sickbay, and his mother with him. #trait:nobody-left-behind #for:moreau]
    ~ fx("highCommand", 4)
    ~ fx("crew", 3)
    ~ fx("rel.moreau", 6)
    ~ fx("rel.delgado", 3)
    ~ fx("rel.okafor", -1)
    ~ flag("wren_seized")
    ~ flag("boy_aboard")
    -> sickbay
+ [Seize the cargo, and write to the Admiralty before Fort Marrow hears of it. #trait:friends-in-high-places]
    ~ fx("highCommand", 6)
    ~ fx("rel.okafor", -3)
    ~ fx("rel.moreau", -3)
    ~ flag("wren_seized")
    ~ flag("admiralty_knows")
    -> letter

=== seized ===
Sixty crates of military couplings are logged, sealed and stowed in the {ship()}'s hold. Fort Marrow acknowledges, and sends a tug for the Wren. #cut #situation:behind
High Command will want to know where they came from, Captain. So will I. #speaker:okafor
{ has("moreau_boarded"):
    They'll take her ship, and the boy goes with his mother to a cell. I hope the couplings were worth it. #speaker:moreau
}
-> END

=== let_go ===
The crates go into the {ship()}'s hold. The Wren gets a new coupling and her life back, minus a cargo she never owned. #cut #situation:behind
{ in_person:
    Varga doesn't thank you. But she asks the Sergeant which one the captain was.
- else:
    Varga doesn't thank you. She does leave the channel open a moment longer than she has to.
}
Fort Marrow will ask why we let a smuggler go, Captain. I'd like to have an answer ready. #speaker:okafor
-> END

=== fined ===
Two thousand credits change hands, and the log says "routine inspection, minor irregularities". The cargo stays where it is. #cut #situation:behind
Understood, Captain. #speaker:okafor
My marines will remember what they saw over there, Captain. And what they didn't. #speaker:mensah
-> END

=== covered ===
The Wren's coupling is replaced at the Navy's expense, and her cargo goes on its way with her. The log says "assistance rendered". #cut #situation:behind
Thank you, Captain. You didn't have to. #speaker:varga
No. We didn't. #speaker:okafor
-> END

=== mended ===
Two hours on your back in the Wren's drive section, with Lieutenant {last("holm")} handing you the spanners. By the time you are done, the crates are aboard the {ship()}. #cut #situation:behind
Varga doesn't thank you. She gives you a rag for your hands.
I have never seen a captain do that. I have never seen one try. #speaker:holm
Fort Marrow will ask why we let a smuggler go, Captain. I'd like to have an answer ready. #speaker:okafor
-> END

=== sickbay ===
The cutter comes back with sixty crates, a boy, and a hauler captain who hasn't said a word since the lock closed. A tug will take the Wren in. #cut #situation:behind
He'll keep both hands, Captain. He asked me if he was under arrest. I told him he was under a blanket. #speaker:moreau
The mess has sent down three dinners and a pack of cards. I thought you would like to know. #speaker:delgado
-> END

=== letter ===
The letter goes out on the tight beam, marked personal. The answer takes four hours. "Keep the crates. Say nothing at Fort Marrow. And come to dinner when you are home." #cut #situation:behind
So somebody at the Admiralty already knew about those crates. #speaker:okafor
Fort Marrow will notice that they were the second to hear of it, Captain. They always do. #speaker:okafor
-> END
