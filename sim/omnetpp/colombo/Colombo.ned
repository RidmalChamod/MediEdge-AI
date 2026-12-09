//
// MediEdge AI, task 2 (#41): Simu5G + Veins scenario on the Colombo SUMO network.
// Based on Simu5G v1.8.1 simulations/nr/cars/Highway.ned (University of Pisa, Simu5G license).
//
// TEST gNBs ONLY: 3 sites placed by hand along the test ambulance route (NW corner -> Gate 1),
// at 1/6, 1/2 and 5/6 of the route, 50 m beside the road, ~1.5 km apart. Replaced by the
// tower layout from task 1 (#40). Positions are in OMNeT++ coordinates (Veins transform of the
// SUMO network: x = sumo_x + 25, y = 4967.43 - sumo_y, margin 25 m):
//   gNodeB1  6.935012 N, 79.854599 E
//   gNodeB2  6.934174 N, 79.866378 E
//   gNodeB3  6.922612 N, 79.866231 E
//

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.networklayer.ipv4.RoutingTableRecorder;
import inet.node.inet.Router;
import inet.node.inet.StandardHost;
import inet.node.ethernet.Eth10G;

import simu5g.world.radio.LteChannelControl;
import simu5g.common.carrierAggregation.CarrierAggregation;
import simu5g.nodes.Upf;
import simu5g.common.binder.Binder;
import simu5g.stack.d2d.binder.D2dBinder;
import simu5g.corenetwork.bearerConfigurator.BearerConfigurator;
import simu5g.corenetwork.coreControl.CoreControl;
import simu5g.nodes.gNodeB;
import simu5g.nodes.NrCar;

import org.car2x.veins.subprojects.veins_inet.VeinsInetManager;

network Colombo
{
    parameters:
        **.cellularNic.hasSdap = default(true);
        double playgroundSizeX @unit(m);
        double playgroundSizeY @unit(m);
        double playgroundSizeZ @unit(m);
        @display("bgb=5326,4992;bgg=500,0,grey95");

    submodules:
        routingRecorder: RoutingTableRecorder {
            @display("p=-300,100;is=s");
        }
        configurator: Ipv4NetworkConfigurator {
            @display("p=-300,300;is=s");
            // same addressing as nr/cars demo.xml, inline so no extra file is needed
            config = xml("<config><interface among='gNodeB* upf*' address='10.x.x.x' netmask='255.255.255.0'/><interface hosts='*' address='192.168.x.x' netmask='255.255.255.0'/></config>");
        }
        veinsManager: VeinsInetManager {
            @display("p=-300,500;is=s");
        }
        channelControl: LteChannelControl {
            @display("p=-300,700;is=s");
        }
        binder: Binder {
            @display("p=-300,900;is=s");
        }
        d2dBinder: D2dBinder {
            @display("p=-300,1100;is=s");
        }
        coreControl: CoreControl {
            @display("p=-300,1300;is=s");
        }
        bearerConfigurator: BearerConfigurator {
            @display("p=-300,1500;is=s");
        }
        carrierAggregation: CarrierAggregation {
            @display("p=-300,1700;is=s");
        }
        server: StandardHost {
            @display("p=4600,400;is=n;i=device/server");
        }
        router: Router {
            @display("p=4100,400;i=device/smallrouter");
        }
        upf: Upf {
            @display("p=3600,400");
        }

        // TEST gNBs (see header)
        gNodeB1: gNodeB {
            @display("p=705,608;is=vl");
            mobility.initFromDisplayString = false;
            mobility.initialX = 705m;
            mobility.initialY = 608m;
        }
        gNodeB2: gNodeB {
            @display("p=2006,704;is=vl");
            mobility.initFromDisplayString = false;
            mobility.initialX = 2006m;
            mobility.initialY = 704m;
        }
        gNodeB3: gNodeB {
            @display("p=1987,1982;is=vl");
            mobility.initFromDisplayString = false;
            mobility.initialX = 1987m;
            mobility.initialY = 1982m;
        }

        // cars are created at run time by veinsManager from SUMO
        car[0]: NrCar;

    connections allowunconnected:
        server.pppg++ <--> Eth10G <--> router.pppg++;
        router.pppg++ <--> Eth10G <--> upf.dnPppg;
        upf.pppg++ <--> Eth10G <--> gNodeB1.ppp;
        upf.pppg++ <--> Eth10G <--> gNodeB2.ppp;
        upf.pppg++ <--> Eth10G <--> gNodeB3.ppp;

        // X2 links between every pair of gNBs (needed for handover)
        gNodeB1.x2++ <--> Eth10G <--> gNodeB2.x2++;
        gNodeB2.x2++ <--> Eth10G <--> gNodeB3.x2++;
        gNodeB1.x2++ <--> Eth10G <--> gNodeB3.x2++;
}
