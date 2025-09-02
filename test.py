import csv

class Section:
    def __init__(self, times, course_id, section_id, instructor):
        self.times = times
        self.course_id = course_id
        self.section_id = section_id
        self.instructor = instructor
    
    def conflicts_with(self, other):
        for day, start, end in self.times:
            for other_day, other_start, other_end in other.times:
                if day == other_day and not (end <= other_start or start >= other_end):
                    return True
        return False
    
    def within_time_range(self, start_time, end_time):
        for _, start, end in self.times:
            if start < start_time or end > end_time:
                return False
        return True
    
    def matches_preferred_days(self, preferred_days):
        # If no preferred days specified, all days are fine
        if not preferred_days:
            return True
        
        # Section days must be a subset of preferred days
        section_days = {day for day, _, _ in self.times}
        for day in section_days:
            if day not in preferred_days:
                return False
        return True

class Course:
    def __init__(self, course_id, title, prereqs, sections):
        self.course_id = course_id
        self.title = title
        self.prereqs = prereqs
        self.sections = sections
    
    def prereqs_met(self, completed_courses):
        for prereq in self.prereqs:
            if prereq not in completed_courses:
                return False
        return True
    
    def courses_took(self, completed_courses):
        if (self.course_id in completed_courses):
            return True
        return False

def schedule_courses(courses, completed_courses, start_time, end_time, preferred_days=None):
    
    # Prereqs check
    prereqs_not_met = []
    courses_already_taken = []
    for course in courses:
        if not course.prereqs_met(completed_courses):
            prereqs_not_met.append(course.course_id)
        if course.courses_took(completed_courses):
            courses_already_taken.append(course.course_id)

    if courses_already_taken:
        print(f"Courses already taken for: {', '.join(courses_already_taken)}")    
        return []
    
    if prereqs_not_met:
        print(f"Prerequisites not met for: {', '.join(prereqs_not_met)}")
        return []
    
    # Filter by time and days
    courses_without_sections = []
    for course in courses:
        filtered_sections = []
        for section in course.sections:
            if (section.within_time_range(start_time, end_time) and 
                section.matches_preferred_days(preferred_days)):
                filtered_sections.append(section)
        course.sections = filtered_sections
        if not course.sections:
            courses_without_sections.append(course.course_id)
    # Courses with no suitable sections
    if courses_without_sections:
        print(f"No suitable sections found for {', '.join(courses_without_sections)} within the given constraints")
        return []
    
    # Sort by lowest number of sections
    courses.sort(key=lambda course: len(course.sections))
    
    schedule_assignment = {}
    results = []
    def backtrack(i):
            
        # If we've assigned all courses, we have a valid schedule
        if i == len(courses):
            schedule = {}
            for course_id, section in schedule_assignment.items():
                schedule[course_id] = section
            results.append(schedule.copy())
            return False
        
        course = courses[i]
        for section in course.sections:
            conflict = False
            for assigned_section in schedule_assignment.values():
                if section.conflicts_with(assigned_section):
                    conflict = True
                    break
            
            if conflict:
                continue
            
            schedule_assignment[course.course_id] = section
            if backtrack(i + 1):
                return True
            del schedule_assignment[course.course_id]
        
        return False
    
    backtrack(0)
    
    if not results:
        return []

    final_schedules = []
    for result in results:
        schedule = []
        for course in courses:
            if course.course_id in result:
                schedule.append((course, result[course.course_id]))
        final_schedules.append(schedule)
        
    return final_schedules

def parse_time(time_str):
    time_str = time_str.strip()
    is_pm = time_str.endswith('PM')
    is_am = time_str.endswith('AM')
    
    time_str = time_str[:-2]
    
    hour, minutes = map(int, time_str.split(':'))
    
    if is_pm and hour < 12:
        hour += 12
    elif is_am and hour == 12:
        hour = 0
    
    return hour * 60 + minutes

def parse_days(days_str):
    return days_str.split('|')

def load_courses_from_csv(degree_reqs_file, schedules_file, completed_courses):
    # Load course prerequisites
    prereqs = {}
    with open(degree_reqs_file, 'r') as file:
        csv_reader = csv.DictReader(file)
        for row in csv_reader:
            course_id = row['course_id']
            title = row['title']
            if 'prerequisites' in row and row['prerequisites'].strip():
                prereq_list = row['prerequisites'].split(',')
            else:
                prereq_list = []
            prereqs[course_id] = {
                'title': title,
                'prereqs': prereq_list
            }
    
    courses = {}
    with open(schedules_file, 'r') as file:
        csv_reader = csv.DictReader(file)
        for row in csv_reader:
            course_id = row['course_id']
            
            
            
            # Create course if it doesn't exist yet
            if course_id not in courses:
                if course_id in prereqs:
                    title = prereqs[course_id]['title']
                    prerequisites = prereqs[course_id]['prereqs']
                else:
                    title = row['title']
                    prerequisites = []
                
                courses[course_id] = Course(
                    course_id=course_id,
                    title=title,
                    prereqs=prerequisites,
                    sections=[]
                )
            
            times = []
            for day in parse_days(row['days']):
                start = parse_time(row['start_time'])
                end = parse_time(row['end_time'])
                times.append((day, start, end))
            
            section = Section(
                times=times,
                course_id=course_id,
                section_id=row['section'],
                instructor=row['instructor']
            )
            
            courses[course_id].sections.append(section)
    
    return list(courses.values())

def print_schedule(schedule, schedule_number=1):
    if not schedule:
        print("No valid schedule could be found.")
        return
    
    print(f"\nSchedule #{schedule_number}:")
    for course, section in schedule:
        print("\n%s: %s" % (course.course_id, course.title))
        print("  Section: %s" % section.section_id)
        print("  Instructor: %s" % section.instructor)
        print("  Meeting times:")
        for day, start, end in section.times:
            start_hour, start_min = divmod(start, 60)
            end_hour, end_min = divmod(end, 60)
            start_ampm = "AM" if start_hour < 12 else "PM"
            end_ampm = "AM" if end_hour < 12 else "PM"
            if start_hour > 12:
                start_hour -= 12
            if end_hour > 12:
                end_hour -= 12
            if start_hour == 0:
                start_hour = 12
            if end_hour == 0:
                end_hour = 12
            print("    %s: %02d:%02d%s - %02d:%02d%s" % 
                (day, start_hour, start_min, start_ampm, end_hour, end_min, end_ampm))

def print_all_schedules(schedules):
    if not schedules:
        print("No valid schedules could be found.")
        return
    
    print(f"Found {len(schedules)} possible schedules:")
    for i, schedule in enumerate(schedules):
        sorted_schedule = sorted(schedule, key=lambda x: min(t[1] for t in x[1].times))
        print_schedule(sorted_schedule, i + 1)


if __name__ == "__main__":
    
    # Load all courses
    
    
    # Test case functions
    def run_test_case(completed_courses, target_courses, time_range, preferred_days):
        
        all_courses = load_courses_from_csv("degree_reqs.csv", "schedules.csv", completed_courses)
        
        if (set(completed_courses) & set(target_courses)):
          matching_courses = set(completed_courses) & set(target_courses)
          print(f"Completed courses that match target courses: {', '.join(matching_courses)}")
          return
        courses_to_schedule = [course for course in all_courses if course.course_id in target_courses]
        # print(completed_courses)
       
        print(", ".join(course.course_id for course in courses_to_schedule))
        if not courses_to_schedule:
            print(f"No courses found with IDs: {', '.join(target_courses)}")
            return
            
        start_time, end_time = time_range
        
        print(f"Scheduling {len(courses_to_schedule)} courses: {', '.join(target_courses)}")
        print(f"Time range: {start_time} - {end_time}")
        print(f"Preferred days: {preferred_days if preferred_days else 'Any'}")
        
        schedules = schedule_courses(
            courses_to_schedule, 
            completed_courses, 
            parse_time(start_time), 
            parse_time(end_time), 
            preferred_days, 
        )
        
        print_all_schedules(schedules)

        #write to csv
        output_file = "potential_schedules.csv"

        with open(output_file, "w", newline='') as outfile:
          writer = csv.writer(outfile)
          writer.writerow([
              "schedule_number", "course_id", "title",
              "section", "instructor", "days", "start_time", "end_time"
          ])

          if schedules:
              for idx, schedule in enumerate(schedules, start=1):
                  sorted_schedule = sorted(schedule, key=lambda x: min(t[1] for t in x[1].times)) # Sort each schedule combination based on time (increasing order)
                  for course, section in sorted_schedule:
                      # Combine all days
                      days_str = "|".join([day for day, _, _ in section.times])
                      
                      # Assume all times in the section are consistent
                      if section.times:
                          start_minutes = section.times[0][1]
                          end_minutes = section.times[0][2]
                      else:
                          start_minutes = end_minutes = None

                      def minutes_to_timestr(m):
                          if m is None:
                              return ""
                          hour = m // 60
                          minute = m % 60
                          ampm = "AM" if hour < 12 else "PM"
                          hour12 = hour if 1 <= hour <= 12 else (hour - 12 if hour > 12 else 12)
                          return f"{hour12}:{minute:02d}{ampm}"

                      start_str = minutes_to_timestr(start_minutes)
                      end_str = minutes_to_timestr(end_minutes)

                      writer.writerow([
                          idx, course.course_id, course.title,
                          section.section_id, section.instructor,
                          days_str, start_str, end_str
                      ])
          else:
              writer.writerow(["No valid schedules found"])

    
    #Test case
              
    run_test_case(
        ["CSE 1320", "CSE 1325", "CSE 2315", "MATH 2425", "MATH 1302", "ENGL 1301"], #list of completed courses
        ["COMS 2302", "CSE 3318", "IE 3301"], #list of target courses
        ("8:00 AM", "10:00 PM"), #(start,end)
        ["Monday","Wednesday","Friday"] #days | None if no preferred days
    )
    
    # run_test_case(
    #     ["CSE 1310", "CSE 1320", "CSE 1325", "CSE 2315", "MATH 2425", "MATH 1302", "ENGL 1301"], #list of completed courses
    #     ["COMS 2302", "CSE 3380", "IE 3301","HIST 1302"], #list of target courses
    #     ("8:00 AM", "9:00 PM"), #(start,end)
    #     ["Monday","Wednesday", "Friday"] #days
    # )

    
    
