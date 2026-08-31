#include <atomic>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>
#include <chrono>

#include <gz/msgs/double.pb.h>
#include <gz/transport/Node.hh>

int main(int argc, char **argv)
{
  const std::string topic =
    argc > 1
      ? argv[1]
      : "/model/fusion_hexa_0/winch/cmd_vel";

  gz::transport::Node node;

  auto pub =
    node.Advertise<gz::msgs::Double>(topic);

  if (!pub)
  {
    std::cerr
      << "ERROR: unable to advertise " << topic
      << std::endl;
    return 2;
  }

  // Allow transport discovery before the first command.
  std::this_thread::sleep_for(std::chrono::milliseconds(40));

  std::cout
    << "READY " << topic
    << std::endl;
  std::cout.flush();

  std::string line;

  while (std::getline(std::cin, line))
  {
    if (line == "quit" || line == "exit")
      break;

    try
    {
      const double value = std::stod(line);

      gz::msgs::Double msg;
      msg.set_data(value);

      pub.Publish(msg);
    }
    catch (...)
    {
      std::cerr
        << "WARN: ignored invalid command: "
        << line << std::endl;
    }
  }

  // Final HOLD.
  gz::msgs::Double stop;
  stop.set_data(0.0);
  pub.Publish(stop);

  return 0;
}
