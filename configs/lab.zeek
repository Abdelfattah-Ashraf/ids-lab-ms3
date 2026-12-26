module MS3LAB;

@load base/frameworks/notice

export {
	redef enum Notice::Type += {
		Tomcat_Manager_Access,
		Jenkins_Script_Console,
		Drupal_Form_Injection,
		DRb_Connection,
		Shell_or_C2_Port,
		Exfil_Port,
	};
}

event http_request(c: connection, method: string, original_URI: string, unescaped_URI: string, version: string)
	{
	if ( /\/manager\// in original_URI )
		NOTICE([$note=Tomcat_Manager_Access,
		        $msg=fmt("Tomcat manager access: %s %s", method, original_URI),
		        $conn=c]);
	if ( /\/script/ in original_URI )
		NOTICE([$note=Jenkins_Script_Console,
		        $msg=fmt("Jenkins script console request: %s %s", method, original_URI),
		        $conn=c]);
	if ( /element_parents/ in original_URI || /post_render/ in unescaped_URI )
		NOTICE([$note=Drupal_Form_Injection,
		        $msg="Drupal form API injection attempt",
		        $conn=c]);
	}

event connection_established(c: connection)
	{
	if ( c$id$resp_p == 9000/tcp )
		NOTICE([$note=DRb_Connection, $msg="Connection to the Ruby DRb service", $conn=c]);
	if ( c$id$resp_p == 4444/tcp || c$id$resp_p == 4445/tcp || c$id$resp_p == 4446/tcp )
		NOTICE([$note=Shell_or_C2_Port, $msg=fmt("Connection to shell/C2 port %s", c$id$resp_p), $conn=c]);
	if ( c$id$resp_p == 9001/tcp )
		NOTICE([$note=Exfil_Port, $msg="Connection to the exfiltration port", $conn=c]);
	}
