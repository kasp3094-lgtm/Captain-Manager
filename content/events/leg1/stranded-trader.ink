// Mayday from the Sable Wren: the first patrol encounter.
//
// An independent hauler says her drive is dead and asks for help. She isn't quite lying and
// she isn't telling the truth: the Wren is waiting to take on smuggled cargo, and the "dead"
// coupling is only worn. What the captain finds depends on how they come in; every ending
// trades one meter against another.
//
// The captain leads it from their chair on the bridge. Before each decision they can ask people what
// they think (#advice) and then decide on a screen of their own (#brief, #decide). The captain never
// speaks: the choices are their words. Lines without #speaker are narration. Tags and functions are
// explained in content/events/README.md.

// The captain saw the boarding party off in the hangar.
VAR in_person = false

-> mayday

=== mayday ===
The captain has the conn. #speaker:quartermaster #situation:adrift
Distress call, Captain, ten minutes old. An independent hauler, the Sable Wren, out of Tamsin. #speaker:ashford
She reports a dead drive coupling and a coolant leak. Three people aboard. Eleven thousand kilometres off our track, on the edge of the Belt. #speaker:ashford
Playing it now, Captain. #speaker:comms-rating
"Any Navy vessel, this is the Sable Wren. Our drive's dead and we're bleeding coolant. We need a coupling and forty litres of coolant, that's all. Please. There's a kid aboard." #speaker:varga
One more thing, Captain. The navigator's night log has her transponder at that same spot since 0300. #speaker:ashford
Five hours adrift, and she didn't call anyone until there was a warship in range. #speaker:ashford
-> answer

= answer
The Sable Wren, an independent hauler, reports a dead drive and a coolant leak. Three aboard, one of them a child. #brief
She lies 11,000 km off our track, on the edge of the Belt. #brief
She has been there since 0300, and called nobody until we came into range. #brief
Fort Marrow expects our first position report at 1800. #brief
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
We're in range, Captain. The Wren is answering. #speaker:ashford #situation:in-range
Navy! Thank the stars. Just float the coupling and the coolant over and we'll be out of your way. No need to come aboard. #speaker:varga
Bridge, engineering. I've been looking at her heat, Captain. A failed coupling bleeds coolant hot; you'd see it from here. #speaker:holm
Her drive section is cold. Stone cold. #speaker:holm
The Sable Wren wants the parts floated across, and nobody aboard. #brief
Her drive section is stone cold. A coupling that had just failed would still be hot. #brief
The parts come to 300 credits. A boarding party takes us an hour. #brief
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

=== holm_asks ===
Wren, this is the {ship()}'s chief engineer. Talk me through it. Which flange let go? #speaker:holm
…The, er. The big one. #speaker:varga
There isn't a big one. Captain, there is nothing wrong with that drive that a spanner wouldn't fix. #speaker:holm
~ fx("rel.holm", 3)
~ flag("wren_lie_caught")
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
A small, fast boat without a transponder was hiding behind a rock. Now she is running for the Belt. #brief
In ten minutes she will be among the rocks, where she can turn and we can't. #brief
The Sable Wren isn't going anywhere, and hasn't said a word about her. #brief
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
    Nothing, Captain. She isn't answering. …Gone into the rocks. #speaker:comms-rating
    -> boarding_party

=== chase ===
The {ship()} comes about at full burn. The runner is faster, and her pilot knows the Belt. Forty minutes later the plot shows nothing but rock. #cut #situation:in-range
Lost her, Captain. But I have her drive signature now. If she ever shows herself again, we'll know her. #speaker:sethi
~ flag("runner_signature")
And the Wren has had forty minutes on her own. #speaker:okafor
-> boarding_party

=== contact_quiet ===
Three hours of silent running. Then the passive array picks up two hulls, not one. #cut #situation:tether
The Wren, Captain, and something else, lying cold in the shadow of that rock. Small. No transponder. #speaker:sensor-supervisor
There's a line between them. They're moving cargo across. #speaker:sensor-supervisor
The Sable Wren isn't alone: a small boat without a transponder lies beside her, in the shadow of a rock. #brief
They are moving cargo from one to the other, along a line. #brief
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
    Long crates, Captain. Four… five. Going from the runner to the Wren. #speaker:sensor-supervisor
    When the {ship()} finally lights up, the runner cuts the line and bolts. The Wren, caught with the crates in her hold, goes nowhere. #situation:in-range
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

=== rules ===
Before we go: rules of engagement? #speaker:mensah

* [By the book. Weapons holstered unless they draw.]
    ~ fx("rel.mensah", 3)
    ~ fx("crew", 1)
    By the book. #speaker:strand
* [Weapons out. If anything moves wrong, put them on the deck.]
    ~ fx("rel.mensah", -2)
    ~ fx("rel.sethi", 2)
    ~ flag("wren_weapons_out")
    …Aye, Captain. #speaker:mensah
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
{ in_person:
    The cutter launches, and the hangar goes quiet. The deck crew look at you, and then at the empty cradle. #cut
    They're across, Captain. The Sergeant will report to the bridge. #speaker:okafor #goto:bridge
- else:
    The cutter crosses. For twenty minutes nobody on the bridge says much. #cut
}
-> report

=== report ===
Captain, {last("strand")}. Three people aboard, like they said. No resistance. #speaker:strand #situation:boarded
Every crate in the hold says "mining equipment". They aren't. Power couplings, military grade, serial numbers ground off. Sixty crates. #speaker:strand
{ has("moreau_boarded"):
    There is a child, Captain. A boy, fifteen, with coolant burns on both hands. They weren't lying about the leak, only about everything else. I've treated him. #speaker:moreau
- else:
    And there's a boy. Fifteen, burns on both hands. So there was a leak, one time. #speaker:strand
}
Their master wants a word with you, Captain. #speaker:strand
Captain. Ilse Varga. The Wren's mine, and so is the debt on her. #speaker:varga
Halvard pays independents to haul what Halvard can't be seen hauling. We sit where we're told and wait. That's the job, or you lose your ship to the bank. #speaker:varga
The coupling really is going. The boy got burned trying to fix it. #speaker:varga
-> verdict

=== verdict ===
Sixty crates of military power couplings, serial numbers ground off, labelled as mining equipment. #brief
{ has("saw_the_crates"):
    We watched them come across from a boat that got away. #brief
}
Captain Varga says Halvard pays her to haul what Halvard can't be seen hauling. Smuggling costs her the ship. #brief
{ has("wren_named_halvard"):
    The crates were for a man at Fort Marrow, she says. Our home port. #brief
}
A boy of fifteen has coolant burns on both hands. A new coupling comes to 300 credits. #brief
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
    ~ flag("wren_named_halvard")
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
