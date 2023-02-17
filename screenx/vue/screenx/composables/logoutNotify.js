import {Notify} from "quasar";

export default function(getExpiration){
	let logoutNotif, expiration, countdownInterval;

    function expTime(){
        if(expiration){
            const d = (expiration - new Date()) / 1000;
            if(d > 0){
                const mins = Math.floor(d / 60);
                const secs = Math.floor(d - 60 * mins);
                return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
            }
            else{
                checkExpiration();
            }
        }
    }

    async function checkExpiration(){
    	expiration = await getExpiration();
        if(expiration){
            expiration = new Date(expiration);
            if(expiration - new Date() < 5 * 60 * 1000){
                if(!logoutNotif){
                    logoutNotif = Notify.create({
                        message: "You will be logged out in less than 5 minutes",
                        caption: expTime(),
                        type: "info",
                        timeout: 0,
                        group: false,
                    });
                }
                if(!countdownInterval){
                    countdownInterval = setInterval(function(){
                        logoutNotif({caption: expTime()})
                    }, 1000);
                }
            }
            else{
                setTimeout(checkExpiration, expiration - new Date() - 5 * 60 * 1000);
            }
        }
        else{
            if(logoutNotif){
                logoutNotif();
                logoutNotif = null;
            }
            if(countdownInterval){
                clearInterval(countdownInterval);
            }
            Notify.create({
                message: "You have been logged out",
                type: "info",
                timeout: 0,
                closeBtn: "Dismiss",
                // actions: [
                //     {
                //         label: "Log in",
                //         type: "a",
                //         href: "/login"   
                //     }
                // ]
            });

        }
    }
    checkExpiration();
    setTimeout(checkExpiration, 60 * 60 * 1000);
}